"""Hold out each real quire. Vary only the reset of the transition counts, never that of the neural state."""
from pathlib import Path
import sys
import numpy as np
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'reverse/neural'))
from model import encode,locations,restore,torch,FOLDS,EOS,GAP
from corpus import pages
from predict import adjust,history,loss,quantize,distribution,SMOOTH,write,read

def partitions(c,y,raw,ids):
    # Counts in true order within each segment. Use disjoint offsets for the
    # (segment, previous sign) pairs, then one cumulative scan in sorted order.
    g=(EOS+1)*np.asarray(ids)+c
    ix=g.argsort(kind='stable')
    begin=np.r_[0,np.flatnonzero(np.diff(g[ix]))+1]
    lengths=np.diff(np.r_[begin,len(ix)])
    states=[]
    for a in (np.eye(EOS+1)[y],raw):
        sums=np.vstack((np.zeros((1,EOS+1)),a[ix].cumsum(0)))
        v=np.empty_like(a)
        v[ix]=sums[:-1]-np.repeat(sums[begin],lengths,axis=0)
        states.append(v)
    return states

@torch.inference_mode()
def measure(ed,ps):
    records=[]
    for fold,qs in enumerate(FOLDS if ed!='sim' else ['T']):
        net=restore('ZL' if ed=='sim' else ed,fold).double().eval()
        for p in ps:
            if p['q'] not in qs:continue
            data=encode(p)
            allq=net(data[:,None,:-1])[0][:,0].softmax(-1).numpy()
            use=data[:,0].numpy()!=GAP
            c=data[:,0].numpy()[use]
            y=data[:,-1].numpy()[use]
            prob=allq[use]
            line=[];par=[];block=0
            for j,i,word,f in locations(p):
                if i==0 and f[4]:block+=1
                if word:
                    line.extend([j]*(len(word)+1))
                    par.extend([block]*(len(word)+1))
            n=int((y==EOS).sum())
            if not n:continue
            record=dict(ed=ed,fold=fold,quire=p['q'],id=p['id'],words=n)
            assert len(line)==len(c)
            for ctx in ('line','paragraph','page'):
                if ctx=='page':state=history(c,y,prob)
                else:state=partitions(c,y,prob,line if ctx=='line' else par)
                for k in SMOOTH:
                    if k is None and ctx!='page':continue
                    q=distribution(quantize(adjust(prob,state,k),c))
                    records.append(dict(**record,context=ctx if k else 'off',b=k or 'off',bits=loss(q,y)))
    return records

def summary(rows):
    overall=[]
    for ed in sorted(set(r['ed'] for r in rows)):
        src=[r for r in rows if r['ed']==ed]
        base=[r for r in src if r['context']=='off']
        for ctx in ('off','line','paragraph','page'):
            scores={}
            for b in (['off'] if ctx=='off' else SMOOTH[:-1]):
                s=[r for r in src if r['context']==ctx and r['b']==b]
                assert [r['id'] for r in base]==[r['id'] for r in s]
                scores[b]=sum(r['bits'] for r in s)/sum(r['words'] for r in s)
            best=min(scores,key=scores.get)
            default=4 if ctx!='off' else 'off'
            s=[r for r in src if r['context']==ctx and r['b']==default]
            d=defaultdict(float)
            prev={'off':'off','line':'off','paragraph':'line','page':'paragraph'}[ctx]
            earlier=[r for r in src if r['context']==prev and r['b']==('off' if prev=='off' else 4)]
            for a,b in zip(s,earlier):
                assert a['id']==b['id']
                d[a['id'] if ed=='sim' else a['quire']]+=b['bits']-a['bits']
            overall.append(dict(ed=ed,context=ctx,pages=len(s),words=sum(r['words'] for r in s),
                           bits_word=scores[default],gain_prev=sum(d.values())/sum(r['words'] for r in s),
                           wins=sum(v>0 for v in d.values()),ties=sum(v==0 for v in d.values()),
                           units=len(d),best_b=best,best_bits_word=scores[best]))
    return overall

def main():
    if '--sim' in sys.argv:
        import csv
        with (ROOT/'private/truth.tsv').open() as f:
            ids={r['id'] for r in csv.DictReader(f,delimiter='\t') if r['method']=='none'}
        ps=[dict(p,q='T',lines=[dict(words=r,head=j%5==0,end=j%5==4) for j,r in enumerate(p['lines'])])
            for p in read(ROOT/'public/test.jsonl') if p['id'] in ids]
        assert len(ps)==40
        rows=measure('sim',ps)
        name='synthetic'
    else:
        rows=sum([measure(ed,pages(ed)) for ed in ['ZL','IT']],[])
        name='manuscript'
    write(ROOT/f'out/{name}_pages.tsv',rows)
    s=summary(rows)
    write(ROOT/f'out/{name}.tsv',s)
    for r in s:print(r)
if __name__=='__main__':main()
