import sys,re,csv
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc=' _oeaydiklrtnqshcpfmg'
rng=np.random.default_rng(420)
def table(name,head):
    f=(D/(name+'.tsv')).open('w')
    t=csv.writer(f,delimiter='\t',lineterminator='\n')
    t.writerow(head.split())
    return t
out=table('tests','book metric observed shuffled p_two')
pred=table('forecast','book from to actual base avoid transition p_base p_avoid p_transition')
def fol(r):return int(re.search(r'\d+',r.p)[0])
for book in ['ZL','IT']:
    runs=[]; prev=None
    for r in read(book):
        r.s=' '.join(r.words)
        if r.kind not in ('P0','P1') or not all(r.words) or len(r.s)<4:
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(r)
        prev=None if r.end else r.p
    runs=[g for g in runs if len(g)>=4]
    pairs=[(a,b) for g in runs for a,b in zip(g,g[1:])]
    print(book,len(pairs),len(set(fol(a) for a,b in pairs)))
    rows=sum(runs,[])
    for r in rows:
        r.bits=''.join(format(abc.index(c),'05b') for c in r.s)
        r.blocks={r.bits[i:i+30] for i in range(len(r.bits)-29)}
        r.grams={r.s[i:i+6] for i in range(len(r.s)-5)}
        r.x=int(r.bits[:20],2)
        r.rot=[int(r.bits[i:20]+r.bits[:i],2) for i in range(20)]
    stats=[]; maps=[]; offset=0
    for g in runs:
        n=len(g)
        maps.append((offset,n))
        for a in g:
            for b in g:
                x=a.x^b.x
                stats.append([x>>15,int(x==0),int(x!=0 and x>>5==x%32768),
                    min((u^b.x).bit_count() for u in a.rot),int(b.x in a.rot[1:] and x!=0),
                    int(bool(a.blocks & b.blocks)),int(bool(a.grams & b.grams))])
        offset+=n*n
    stats=np.array(stats)
    def score(index):
        v=stats[index]
        return np.r_[np.bincount(v[:,0],minlength=32)/len(v),v[:,1:].mean(0)]
    offsets=np.concatenate([np.full(n-1,o) for o,n in maps])
    sizes=np.concatenate([np.full(n-1,n) for o,n in maps])
    group=np.repeat(np.arange(len(runs)),[len(g) for g in runs])
    ii=np.where(np.diff(group)==0)[0]
    starts=np.repeat(np.cumsum([0]+[len(g) for g in runs[:-1]]),[len(g) for g in runs])
    def measure(order):
        loc=order-starts
        return score(offsets+sizes*loc[ii]+loc[ii+1])
    obs=measure(np.arange(len(rows)))
    sim=np.array([measure(np.argsort(group+rng.random(len(rows)))) for _ in range(1999)])
    for name,v,y in zip([f'xor{i:05b}' for i in range(32)]+['same20','mask4','rotate_distance','rotate_exact','shared30','shared6'],obs,sim.T):
        p=min(1,2*(1+min(sum(y>=v),sum(y<=v)))/2000)
        out.writerow([book,name,v,y.mean(),p])
        if p<.01 or not name.startswith('xor'):print(name,round(v,5),round(y.mean(),5),p)
    totals=defaultdict(lambda:np.zeros(17))
    def keys(a,b):
        for k in [(b.lang,a.start),(b.lang,a.start,a.s[0])]:
            yield (None,k)
            yield (fol(a),k)
    for a,b in pairs:
        for k in keys(a,b):totals[k][abc.index(b.s[0])-2]+=1
    scores=defaultdict(list)
    for a,b in pairs:
        t,u,v,w=[totals[k] for k in keys(a,b)]
        base=t-u+0.5
        base/=base.sum()
        avoid=base.copy()
        avoid[abc.index(a.s[0])-2]*=.5
        avoid/=avoid.sum()
        trans=v-w+50*base
        trans/=trans.sum()
        probs=np.array([base,avoid,trans])
        j=abc.index(b.s[0])-2
        guesses=probs.argmax(1)
        pred.writerow([book,a.name,b.name,b.s[0],*[abc[i+2] for i in guesses],*probs[:,j]])
        scores[fol(a)].append(np.r_[-np.log2(probs[:,j]),guesses==j])
    s=np.array([np.sum(z,axis=0) for z in scores.values()])
    print('loss,accuracy',s.sum(0)/len(pairs))
    ix=rng.integers(len(s),size=(5000,len(s)))
    gain=(s[:,0,None]-s[:,1:3])[ix].sum(1)/np.array(list(map(len,scores.values())))[ix].sum(1)[:,None]
    print('gain CI',np.percentile(gain,[2.5,97.5],axis=0))

    inner=(np.arange(len(rows))!=starts)&(np.r_[np.diff(group),1]==0)
    def fixed():
        z=np.arange(len(rows))
        z[inner]=z[inner][np.argsort(group[inner]+rng.random(inner.sum()))]
        return measure(z)
    control=np.array([fixed() for _ in range(1999)])
    for name,i in [('fixed_first',0),('fixed_30',-2),('fixed_6',-1)]:
        y=control[:,i]
        v=obs[i]
        p=min(1,2*(1+min(sum(y>=v),sum(y<=v)))/2000)
        print(name,v,y.mean(),p)
        out.writerow([book,name,v,y.mean(),p])
    for c in 'oydqs':
        counts=Counter(b.s[0] for a,b in pairs if a.s[0]==c)
        print(c,counts.total(),counts.most_common(4))
    print('xor3',Counter(a.s[0]+b.s[0] for a,b in pairs if a.x>>15 ^ b.x>>15 ==3).most_common(5))
