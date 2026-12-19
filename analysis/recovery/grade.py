"""Evaluate saved predictions. No inference or tuning here."""
from pathlib import Path
import numpy as np
from collections import Counter
import csv, json, statistics
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'out'
MODES=('author','raw','lstm','lstm_raw','conv','counts')
TAGS=('none','parity','interval','parity_pad','interval_pad')
def read(name):
    with (ROOT/name).open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream,delimiter='\t'))
def write(name,data):
    with (OUT/name).open('w',encoding='utf-8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=data[0],delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def ids(rr):
    d={r['id']:r for r in rr}
    assert len(d)==len(rr)
    return d

def prefix(reference,buf):
    return 280-(int(reference,16)^int(buf,16)).bit_length()
def auc(x,y):
    diff=np.subtract.outer(x,y)
    return (np.mean(diff>0)+.5*np.mean(diff==0))

def grade_reading(pred,truth,mode):
    assert pred.keys()==truth.keys()
    base=[float(pred[k]['score']) for k,t in truth.items() if t['method']=='none'] if 'score' in next(iter(pred.values())) else []
    rows=[]
    for channel in TAGS:
        group=[k for k,t in truth.items() if t['method']==channel]
        scores=[float(pred[k]['score']) for k in group] if base else []
        exact=sum(bool(truth[k]['message']) and truth[k]['message']==pred[k]['message'] for k in group)
        wrong=sum(bool(pred[k]['message']) and truth[k]['message']!=pred[k]['message'] for k in group)
        rows.append(dict(model=mode,method=channel,pages=len(group),exact=exact,wrong=wrong,
                     abstain=len(group)-exact-wrong,auc=auc(scores,base) if base and channel!='none' else '',
                     positive_half=sum(s>=.5 for s in scores) if base else ''))
    return rows

def agreement(truth,pred,mode):
    rows=[]
    for k,t in truth.items():
        if t['method']!='interval':continue
        n=8*(5+len(t['message'].encode()))
        p=pred[k]
        lead=prefix(t['packet'],p['stream'])
        rows.append(dict(model=mode,id=k,required=n,prefix=min(lead,n),raw_prefix=lead,
                        length_ok=int(lead>=8),exact=int(p['message']==t['message'])))
    return rows

def evaluate():
    truth=ids(read('private/truth.tsv'))
    assert len(truth)==200 and Counter(r['method'] for r in truth.values())==dict.fromkeys(TAGS,40)
    assert len({r['message'] for r in truth.values() if r['message']})==160
    combined=read('out/forecasts.tsv')
    models={mode:ids([r for r in combined if r['model']==mode]) for mode in MODES}
    models['blind']=ids(read('out/blind.tsv'))
    models['unlocked']=ids(read('out/unlocked.tsv'))
    first={k:dict(id=k,score=r['first_k'],message='') for k,r in models['author'].items()}
    assert all(t['method']==models['unlocked'][k]['method']+('_pad' if models['unlocked'][k]['mask']=='1' else '') and t['message']==models['unlocked'][k]['message'] for k,t in truth.items())
    readings=[]
    for name,p in models.items():readings.extend(grade_reading(p,truth,name))
    readings.extend(grade_reading(first,truth,'k_only'))
    write('readings.tsv',readings)
    old=ids([r for r in read('../hidden/private/truth.tsv') if r['method']!='negative'])
    write('dev_readings.tsv',grade_reading(ids(read('blind/predictions.tsv')),old,'blind_dev'))
    neutral=sorted([k for k,r in truth.items() if r['method']=='none'],key=lambda x:int(truth[x]['block']))
    assert [truth[k]['lang'] for k in neutral]==list('A'*20+'B'*20)
    n=np.array([int(models['author'][k]['signs']) for k in neutral])
    ref=np.array([float(models['author'][k]['bits']) for k in neutral])
    rng=np.random.default_rng(413221)
    samples=np.hstack([rng.integers(0,20,(10000,20)),rng.integers(20,40,(10000,20))])
    metrics=[]
    streams={}
    for mode in MODES:
        v=models[mode]
        readings_control=[v[k] for k in neutral]
        x=np.array([float(r['bits']) for r in readings_control])
        b=((x-ref)[samples].sum(1)/n[samples].sum(1))
        lo,hi=np.percentile(b,[2.5,97.5])
        metrics.append(dict(model=mode,signs=n.sum(),bpc=x.sum()/n.sum(),delta=(x-ref).sum()/n.sum(),
                    lo=lo,hi=hi,tv=sum(float(r['tv']) for r in readings_control)/n.sum(),
                    top=sum(int(r['agree']) for r in readings_control)/n.sum()))
        streams[mode]=agreement(truth,v,mode)
    write('metrics.tsv',metrics)
    rounded=read('out/rounded.tsv')
    for digits in sorted({int(x['digits']) for x in rounded}):
        f=ids([x for x in rounded if int(x['digits'])==digits])
        assert f.keys()==truth.keys()
        label='round_'+str(digits)
        streams[label]=agreement(truth,f,label)
    totals=[]
    for label,lines in streams.items():
        words=[r['prefix'] for r in lines]
        totals.append(dict(model=label,pages=len(lines),minimum=min(words),median=statistics.median(words),maximum=max(words),
                      length_ok=sum(r['length_ok'] for r in lines),exact=sum(r['exact'] for r in lines)))
    assert all(r['raw_prefix']==280 for r in streams['author'])
    write('precision.tsv',totals)
    write('leading.tsv',sum(streams.values(),[]))
    grid=[r for r in read('out/test_strength.tsv') if r['id'] in neutral]
    test=[]
    for src in read('out/strength.tsv'):
        g=[r for r in grid if r['b']==src['b']]
        assert len(g)==40
        test.append(dict(b=src['b'],train=src['bpc'],test=sum(float(r['bits']) for r in g)/sum(int(r['steps']) for r in g)))
    write('strength_check.tsv',test)
    print('Compared',len(models),'readers,',len(streams),'prefix tests,',len(neutral),'neutral pages.')
if __name__=='__main__':evaluate()
