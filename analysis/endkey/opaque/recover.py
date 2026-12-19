"""Recover unlabelled partitions. No textual values of endings reach the rankers."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
import random,sys, csv, json, numpy as np
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'context'))
import predict as ctx

def read():
    labels=list(range(5))
    random.Random(63918).shuffle(labels)
    decode={v:ctx.E[i] for i,v in enumerate(labels)}
    out=defaultdict(list)
    source=json.loads((B.parents[1]/'open56/data.json').read_text())
    lengths={('open56',a):len(row) for g in source for par in g for a,row in par.items()}
    for src in ('ZL','IT'):
        lengths.update({(src,row.name):len(row.words) for row in ctx.iv.read(src) if row.kind.startswith('P')})
    for src,f,addr,i,p,z,l,r in ctx.rows:
        n=lengths[src,addr]
        group=(f,p,ctx.BINS[src,addr,i])
        valid=not {l,r}&{'?','@','^','$'}
        out[src].append((labels[z],group,(i-1)/max(1,n-1),valid,(l,l[-2:],r,r[:2])))
    return decode,out

def single(rows):
    groups=defaultdict(list)
    for z,group,x,*_ in rows:
        groups[group[:2]].append((z,x))
    sums=np.zeros((5,2))
    for group in groups.values():
        a=np.array(group)
        for z in range(5):
            pos=a[a[:,0]==z,1]
            neg=a[a[:,0]!=z,1]
            if len(pos)*len(neg)==0: continue
            sums[z]+=[(.5+.5*np.sign(pos[:,None]-neg)).sum(),len(pos)*len(neg)]
    return sorted(((a/b,i,int(b)) for i,(a,b) in enumerate(sums)),reverse=True)

def split(rows,omit):
    left=sorted(set(range(5))-{omit})
    def mi(pair):
        counts=np.zeros((3,2))
        for z,group,*_ in rows:
            if z!=omit:counts['kth'.index(group[1][-1]),int(z in pair)]+=1
        p=counts/counts.sum()
        expected=p.sum(axis=0)[None,:]*p.sum(axis=1)[:,None]
        return (p*np.log2(p/expected)).sum()
    return sorted([(mi((left[0],x)),(left[0],x),tuple(v for v in left[1:] if v!=x)) for x in left[1:]],reverse=True)

def contrasts(rows,pair,strict):
    items=[]; idx=defaultdict(list)
    for z,group,_,valid,words in rows:
        if z not in pair or (strict and not valid):continue
        idx[group].append(len(items))
        items.append((int(z==pair[0]),list(enumerate(words))))
    y=np.array([i for i,_ in items],dtype=float)
    freq=Counter();sums=Counter()
    for ids in idx.values():
        y[ids]-=y[ids].mean()
        for i in ids:
            for w in items[i][1]:
                freq[w]+=1;sums[w]+=y[i]
    return freq,sums,y,[ws for _,ws in items],idx

def corr(a,b,rng,reps):
    f,s,_,_,_=a
    g,_,y,features,groups=b
    weights=np.array([sum(s[w]/(10+f[w]+g[w]) for w in row) for row in features])
    v=np.zeros(1+reps)
    for ids in groups.values():
        if len(ids)<2 or np.all(y[ids]==0):continue
        h=np.tile(y[ids],(reps+1,1))
        if reps:h[1:]=rng.permuted(h[1:],axis=1)
        v+=h@weights[ids]
    return v

def main():
    decoded,sets=read()
    rng=np.random.default_rng(87322)
    print('Labels',decoded)
    pairs=[]
    for src,rows in sets.items():
        rank=single(rows)
        print(src,'single',[(decoded[i],round(v,5),n) for v,i,n in rank])
        parts=split(rows,rank[0][1])
        print(src,'two pairs',[(tuple(decoded[i] for i in a),tuple(decoded[i] for i in b),round(v,6)) for v,a,b in parts])
        pairs.append((rank[0][1],parts[0][1:]))
    print('Same ranking winners',len(set(pairs))==1)
    a,b=pairs[0][1]
    result=[]
    for strict in (False,True):
        ta,tb=map(lambda pair:contrasts(sets['open56'],pair,strict),(a,b))
        score=corr(ta,tb,rng,0)[0]
        orient=np.sign(score)
        links=[(decoded[z],decoded[v]) for z,v in zip(a,b if orient>0 else b[::-1])]
        print('strict',strict,'score on open56',round(score,6),'links',links)
        for src in ('ZL','IT'):
            A,B2=map(lambda pair:contrasts(sets[src],pair,strict),(a,b))
            left=orient*corr(ta,B2,rng,1999)
            right=orient*corr(tb,A,rng,1999)
            for name,v in [('a_to_b',left),('b_to_a',right),('joint',left+right)]:
                row=[int(strict),src,name,round(v[0],6),round(v[1:].std(),6),(1+int((v[1:]>=v[0]-1e-10).sum()))/len(v)]
                result.append(row)
                print(*row)
    with (B/'orientation.tsv').open('w') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([['strict','src','test','score','null_sd','p'],*result])
if __name__=='__main__':main()
