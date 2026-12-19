"""Independent check of both the published test and locality-preserving variants."""
from corpus import *
import numpy as np
import random,math
from itertools import combinations
def parts(w,strip=True):
    s=glyphs(w)
    if strip:s=s.removeprefix('o')
    if len(s)<4:return None
    return s[:2],s[-2:],len(s)
def collision(items):
    return sum(v*(v-1)//2 for v in Counter(items).values())
def counts(entries):
    b=p=s=t=0
    for ring in entries:
        x=[v for v in ring if v is not None]
        t+=len(x)*(len(x)-1)//2
        p+=collision(v[0] for v in x)
        s+=collision(v[1] for v in x)
        b+=collision(v[:2] for v in x)
    return b,p-b,s-b,p+s-2*b,t
def facsimile():
    rng=random.Random(34)
    bank=groups()['paper']
    rows=[]
    for strip in [True,False]:
        rings=[[parts(w,strip) for a,w in bank.items() if pg(a)==p] for p in sorted(SIG)]
        pop=sum(rings,[])
        bounds=np.cumsum([0]+list(map(len,rings)))
        obs=counts(rings)
        shuffles=[]
        for j in range(1000):
            rng.shuffle(pop)
            shuffles.append(counts([pop[a:b] for a,b in zip(bounds,bounds[1:])]))
        d=np.asarray(shuffles,dtype=int)
        for k,r in enumerate(['both','prefix_only','suffix_only','one','total']):
            rows.append((int(strip),sum(v is not None for v in pop),r,obs[k],np.mean(d[:,k]),int(np.sum(d[:,k]>=obs[k]))))
        if strip:assert obs==(31,220,235,455,2964),obs
    table('repeat.tsv','trim_o n measure observed published_null_replayed at_least_1000',rows)
def ids(x):
    labels={}
    return np.array([labels.setdefault(o,len(labels)) for o in x],dtype=np.int16)
def pack(records):
    # records contain panel, prefix, suffix, length
    a,b,c,d=zip(*records)
    return [ids(v) for v in (a,b,c,d)]
def grouping(groups):
    bins=defaultdict(list)
    for i,k in enumerate(groups):bins[k].append(i)
    return [np.asarray(v,dtype=np.int32) for v in bins.values()]
def edge(a):
    rows=[(i,j) for g in grouping(a) for i,j in combinations(g,2)]
    if not rows:return np.array([[],[]],dtype=np.int32)
    return np.array(rows,dtype=np.int32).T.copy()
def vector(seq):
    p,x,y,L=pack(seq)
    i,j=edge(p)
    eq1=x[i]==x[j];eq2=y[i]==y[j]
    ix,jx=i[eq1],j[eq1]
    all1=int(eq1.sum());all2=int(eq2.sum());both=int((eq1&eq2).sum())
    ref=(both,all1-both,all2-both,all1+all2-2*both)
    return p,x,y,L,i,j,ix,jx,np.asarray(ref),all1,all2
def permutation(group,n,rng):
    # All columns are shuffled uniformly within disjoint exchangeable groups.
    result=np.tile(np.arange(sum(len(v) for v in group),dtype=np.int32),(n,1))
    for ix in group:
        if len(ix)>1:result[:,ix]=rng.permuted(result[:,ix],axis=1)
    return result
def compare(seq,rng,n=19999,mode='between',batch=384):
    p,x,y,L,i,j,ix,jx,ref,all1,all2=vector(seq)
    blocks=grouping({'between':[0]*len(p),'local':p,'length':zip(p,L),'pooled_length':L}[mode])
    samples=[]
    for k in range(0,n,batch):
        perm=permutation(blocks,min(batch,n-k),rng)
        if mode in ('between','pooled_length'):
            # Keep each complete pair together. Exchange only the panel labels.
            u=x[perm];v=y[perm]
            f=u[:,i]==u[:,j];g=v[:,i]==v[:,j]
            b=(f&g).sum(1);m=f.sum(1);l=g.sum(1)
        else:
            # Keep x and both within-panel margins fixed. Only suffixes move.
            v=y[perm]
            b=(v[:,ix]==v[:,jx]).sum(1);m=all1;l=all2
        samples.append(np.array([b,m-b,l-b,m+l-2*b]).T)
    sim=np.concatenate(samples)
    if mode in ('local','length'):
        assert np.all(sim[:,3]+2*sim[:,0]==all1+all2)
        assert np.all(sim[:,1:3].sum(1)==sim[:,3])
    return ref,sim
def main():
    facsimile()
    rng=np.random.default_rng(408381)
    result=[];cases=[];margins=[]
    for name,pool in groups().items():
        if name not in ('paper','agree','one','ZL','IT','plainZL','paperIT'):continue
        for trim in (True,False):
            pairs=[(pg(a),*parts(w,trim)) for a,w in pool.items() if parts(w,trim)]
            local=defaultdict(list)
            for a,w in pool.items():
                z=parts(w,trim)
                if z:
                    p=pg(a);local[p].append(z)
                    cases.append((name,int(trim),p,a,w,*z))
            expected=0
            for p,items in local.items():
                b,u,v,o,n=counts([items]);pp=b+u;ss=b+v
                eb=pp*ss/n if n else 0
                expected+=eb
                margins.append((name,int(trim),p,len(items),n,pp,ss,b,o,eb,pp+ss-2*eb))
            for mode in ('between','pooled_length','local','length'):
                obs,sim=compare(pairs,rng,mode=mode)
                assert tuple(obs)==counts(local.values())[:4]
                if mode=='local':assert abs(sim[:,0].mean()-expected)<.35
                for j,metric in enumerate(['both','prefix_only','suffix_only','one']):
                    a=obs[j];s=sim[:,j];n=len(s)
                    ge=int(sum(s>=a));le=int(sum(s<=a))
                    result.append((name,int(trim),len(pairs),mode,metric,a,s.mean(),s.std(),ge,le,n,(1+ge)/(1+n),(1+le)/(1+n)))
            print(name,trim,len(pairs),obs,'local expected both',round(expected,3),flush=True)
    table('parts.tsv','set trim_o panel id word first last length',cases)
    table('conditional.tsv','set trim_o n null measure actual mean std ge le trials high low',result)
    table('margins.tsv','set trim_o panel n pairs P S both one expected_both expected_one',margins)
if __name__=='__main__':main()
