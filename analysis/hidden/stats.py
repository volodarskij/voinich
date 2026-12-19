"""Evaluate channels after readers have submitted their answers. Ratios in [0,1] except pp."""
import csv,json,math,sys,zlib
import numpy as np
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'reverse'))
from corpus import ABC,write
from engine.mix import rule
ORDER=['none','parity','parity_pad','interval','interval_pad','negative']
def records(path):
    with (ROOT/path).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def indexed(path):
    rr=records(path)
    entries={r['id']:r for r in rr}
    assert len(entries)==len(rr)
    return entries
def texts(file):
    return [json.loads(x) for x in (ROOT/file).read_text().splitlines()]
def metrics(p,t):
    lines=p['lines']
    ws=sum(lines,[])
    n=len(ws)
    assert n==300 and len(lines)==30 and all(len(r)==10 for r in lines)
    assert all(w and set(w)<=set(ABC) for w in ws)
    pairs=[(a,b) for row in lines for a,b in zip(row,row[1:])]
    assert n+sum(map(len,ws))==int(t['steps'])
    return dict(id=p['id'],lang=p['lang'],method=t['method'],block=t['block'],
            bits=float(t['cost'])/n,begin_bits=float(t['first_cost'])/n,
            length=sum(map(len,ws))/n,different=len(set(ws))/n,
            same=np.mean([a==b for a,b in pairs]),one_edit=np.mean([rule(a,b) is not None for a,b in pairs]),
            pf=np.mean([r[0][0] in 'pf' for r in lines[::5]]),odd=np.mean([ABC.index(w[0])%2 for w in ws[:280]]),
            first=ws[0],consumed=int(t['consumed']))
def compare():
    truth=indexed('private/truth.tsv')
    base=texts('public/challenge.jsonl')+texts('public/negative.jsonl')
    rows=[metrics(p,truth[p['id']]) for p in base]
    assert len(rows)==len(truth)==416
    write(ROOT/'properties.tsv',rows)
    summary=[]
    numeric=list(rows[0])[4:-2]
    for m in ORDER:
        subset=[r for r in rows if r['method']==m]
        words=Counter(r['first'] for r in subset)
        heads=Counter(r['first'][0] for r in subset)
        summary.append(dict(method=m,n=len(subset),**{k:np.mean([r[k] for r in subset]) for k in numeric},
                     first_types=len(words),first_sign=heads.most_common()[0][0],first_rate=max(heads.values())/len(subset),
                     same_initial=sum(x*(x-1) for x in heads.values())/(len(subset)*(len(subset)-1)),
                     mean_steps=np.mean([r['consumed'] for r in subset])))
    write(ROOT/'summary.tsv',summary)
    stats=[]
    rng=np.random.default_rng(81471)
    signs=rng.choice([-1.,1.],size=(49999,64))
    for k in numeric:
        values={m:np.array([r[k] for r in sorted(rows,key=lambda y:int(y['block'])) if r['method']==m]) for m in ORDER}
        for m in ORDER[1:-1]:
            delta=values[m]-values['none']
            stats.append(dict(metric=k,method=m,primary=int(k in ('bits','length') and m.endswith('_pad')),
              delta=delta.mean(),sd=delta.std(ddof=1),wins=int((delta>0).sum()),
              p=(1+np.sum(abs(signs@delta)>=abs(delta.sum())-1.e-10))/50000))
    write(ROOT/'paired.tsv',stats)
def grade(name,fname,truth):
    out=[]
    guess=indexed(fname)
    for m in ORDER:
        cases=[k for k in guess if truth[k]['method']==m]
        if not cases:continue
        real=[truth[k]['message'] for k in cases]
        pred=[guess[k]['message'] for k in cases]
        right=sum(bool(x) and x==y for x,y in zip(real,pred))
        wrong=sum(bool(y) and x!=y for x,y in zip(real,pred))
        empty=sum(not y for y in pred)
        assert right+wrong+empty==len(cases)
        if 'mask' in guess[cases[0]]:
            known=sum((guess[k]['method']+('_pad' if guess[k]['mask']=='1' else ''))==('none' if m=='negative' else m) for k in cases)
        else:known=''
        auc=paired=''
        if m not in ('negative','none') and 'score' in guess[cases[0]]:
            scores={truth[k]['block']:float(guess[k]['score']) for k in guess if truth[k]['method']=='none'}
            a=np.array([float(guess[k]['score']) for k in cases])
            b=np.array([scores[truth[k]['block']] for k in cases])
            assert np.isfinite(a).all() and np.isfinite(b).all()
            def rate(d):return float((d>0).mean()+.5*(d==0).mean())
            auc=rate(a[:,None]-b[None,:])
            paired=rate(a-b)
        out.append(dict(set=name,method=m,n=len(cases),exact=right,incorrect=wrong,empty=empty,method_ok=known,auc=auc,paired=paired))
    return out
def score():
    t=indexed('private/truth.tsv')
    data=[]
    for a,b in [('clear','reader/clear.tsv'),('unlocked','reader/unlocked.tsv'),('negative','reader/negative.tsv'),('discovery','judge/predictions.tsv')]:
        data+=grade(a,b,t)
    for a,b in [('new_discovery','hold/discovered.tsv'),('new_clear','hold/clear.tsv'),('new_unlocked','hold/unlocked.tsv')]:
        data+=grade(a,b,indexed('private/fresh.tsv'))
    write(ROOT/'results.tsv',data)
if __name__=='__main__':
    compare()
    if '--basic' not in sys.argv:score()
