"""Scoring only. This is the first point where the models meet the test divisions."""
from prepare import D,write
from collections import Counter,defaultdict
import csv,math,sys
import numpy as np

def load(path):
    with open(D/(path+'.tsv')) as f:return list(csv.DictReader(f,delimiter='\t'))

def indexed(path):
    rows=load(path)
    ans={r['id']:r for r in rows}
    assert len(rows)==len(ans)
    return ans

def goldmap(text,r):
    w=r['words'].split()
    assert ''.join(w)==text and len(r['cuts'])==len(w)-1
    a=np.full(len(text)-1,'-')
    a[np.cumsum(list(map(len,w)))[:-1]-1]=list(r['cuts'])
    return a

def ap(y,p):
    order=np.argsort(-p)
    yy=y[order].astype(int).cumsum()
    idx=np.flatnonzero(np.r_[np.diff(p[order])!=0,True])
    return ((yy[idx]/(idx+1))*np.diff(yy[idx],prepend=0)).sum()/yy[-1]

def spans(b):
    pos=[0]+list(np.flatnonzero(b)+1)+[len(b)+1]
    return set(zip(pos,pos[1:]))

def data(ed):
    seq=indexed(f'data/{ed}_test')
    truth=indexed(f'data/{ed}_gold')
    main=indexed(f'out/{ed}')
    others={} if ed=='toy' else {k:indexed(f'out/{ed}_{k}') for k in ('large','char','wide','open','hybrid')}
    if others:base=indexed(f'baselines/{ed}')
    records=[]
    for id,r in seq.items():
        text=r['text']; g=goldmap(text,truth[id])
        q=main[id]
        probs=lambda z:np.fromstring(z,sep=' ')
        flag=lambda s:np.array([v=='1' for v in s])
        raw=probs(q['prob'])
        assert np.array_equal(raw>=.5,flag(q['mask']))
        scores=dict(hidden=raw,em=probs(q['em_prob']),viterbi=flag(q['viterbi'])*1.)
        for k,v in q.items():
            if k.startswith('mask') and k!='mask':scores[k]=flag(v)*1.
        price=dict(hidden=float(q['bits']),em=float(q['em_bits']))
        if others:
            scores.update(hybrid=probs(others['hybrid'][id]['prob']),open=probs(others['open'][id]['prob']),large=probs(others['large'][id]['prob']),bpe=probs(base[id]['rank']),pmi=probs(base[id]['pmi']))
            bpe=flag(base[id]['bpe'])
            price.update({k:float(v[id]['bits']) for k,v in others.items()})
        masks={k:v>=.5 for k,v in scores.items()}
        if others:masks.update(bpe=bpe,pmi=scores['pmi']>0)
        assert all(len(v)==len(g) for v in scores.values())
        records.append(dict(id=id,leaf=id.split('.')[0][:-1],text=text,g=g,s=scores,m=masks,price=price))
    return records

def tabulate(ed):
    rr=data(ed)
    leaves=sorted(set(r['leaf'] for r in rr))
    assert len(leaves)==12
    by=[leaves.index(r['leaf']) for r in rr]
    rng=np.random.default_rng(358013)
    idx=rng.integers(len(leaves),size=(19999,len(leaves)))
    def groups(a):
        return np.bincount(by,weights=a,minlength=12)
    def sample(a):
        return a[idx].sum(1)
    def interval(x):
        lo,hi=np.quantile(x,[.025,.975])
        return dict(lo=lo,hi=hi)
    den=groups([len(r['text']) for r in rr])
    price={k:groups([r['price'][k] for r in rr]) for k in rr[0]['price']}
    lm=[];perleaf=[]
    for k,bits in price.items():
        d=bits-price['hidden']
        lm.append(dict(ed=ed,method=k,n=int(den.sum()),bpc=bits.sum()/den.sum(),
             gain_hidden=d.sum()/den.sum(),**interval(sample(d)/sample(den)),wins=int((d>0).sum())))
    for j,f in enumerate(leaves):
        perleaf.append(dict(ed=ed,leaf=f,n=int(den[j]),**{k:v[j]/den[j] for k,v in price.items()}))
    g=np.concatenate([r['g'] for r in rr])
    metrics=[];delta=[];stability=[]
    for scope in ('all','skip_commas'):
        keep=np.ones(len(g),dtype=bool) if scope=='all' else g!=','
        y=(g[keep]!='-')
        truth=groups([sum(r['g']!='-') if scope=='all' else sum(r['g']=='.') for r in rr])
        fboots={}
        for k in rr[0]['m']:
            cut=np.concatenate([r['m'][k] for r in rr])[keep]
            sc=np.concatenate([r['s'][k] for r in rr])[keep]
            est=groups([sum(r['m'][k] & ((r['g']!=',') if scope!='all' else True)) for r in rr])
            tp=groups([sum(r['m'][k] & ((r['g']=='.') if scope!='all' else (r['g']!='-'))) for r in rr])
            pred,correct,true=int(est.sum()),int(tp.sum()),int(truth.sum())
            assert correct==int((cut&y).sum()) and pred==int(cut.sum()) and true==int(y.sum())
            F=2*correct/(pred+true)
            boots=2*sample(tp)/sample(est+truth)
            fboots[k]=(F,boots)
            exact=complete=''
            if scope=='all':
                exact=sum(len(spans(r['m'][k]) & spans(r['g']!='-')) for r in rr)
                complete=sum(np.array_equal(r['m'][k],r['g']!='-') for r in rr)
            metrics.append(dict(ed=ed,scope=scope,method=k,n=len(y),gold=true,pred=pred,hits=correct,
                    precision=correct/pred if pred else 0,recall=correct/true,f1=F,**interval(boots),
                    ap=ap(y,sc),base=y.mean(),units=(true+len(rr)) if scope=='all' else '',
                    units_correct=exact,lines=len(rr),lines_correct=complete))
            if scope=='all' and k!='hidden':
                base=np.concatenate([r['m']['hidden'] for r in rr])
                stability.append(dict(ed=ed,other=k,shared=int((base&cut).sum()),
                            dice=2*(base&cut).sum()/(base.sum()+cut.sum()),changed=int((base!=cut).sum())))
        for k,(v,x) in fboots.items():
            if k!='hidden':delta.append(dict(ed=ed,scope=scope,ref=k,diff=fboots['hidden'][0]-v,**interval(fboots['hidden'][1]-x)))
    # Draw independently from the exact list of circular shifts of each line.
    matches=np.zeros(19999,dtype=int)
    expectation=0
    for r in rr:
        y=(r['g']!='-').astype(int);m=r['m']['hidden'].astype(int)
        a=np.correlate(np.r_[m,m[:-1]],y,'valid')
        assert len(a)==len(m) and a[0]==int(m@y)
        matches+=rng.choice(a,size=len(matches))
        expectation+=a.mean()
    c=metrics[0]
    null=2*matches/(c['gold']+c['pred'])
    shift=[dict(ed=ed,expected=expectation,expected_f1=2*expectation/(c['gold']+c['pred']),
                **interval(null),tail=(1+sum(matches>=c['hits']))/(1+len(matches)))]
    for v in metrics:
        if v['scope']=='all':print(ed,v['method'],*(round(v[t],5) for t in ('precision','recall','f1','ap')),v['units_correct'],v['lines_correct'])
    print(ed,'shift',shift[0])
    for v in lm:print(v)
    return lm,perleaf,metrics,delta,stability,shift

def main():
    all_results=[tabulate(ed) for ed in ('ZL','IT','toy')]
    for name,rows in zip(['prediction','leaves','accuracy','contrasts','agreement','shift'],zip(*all_results)):
        write(D/f'out/{name}.tsv',[r for table in rows for r in table])
if __name__=='__main__':main()
