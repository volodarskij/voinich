"""Use only matches of identical words in the prefix to identify a passage."""
from collections import Counter, defaultdict
from bisect import bisect_right
import json
import numpy as np
from corpus61 import BASE,OUT,save,control,historic,stream,book

def links(words):
    prev={}
    for i,w in enumerate(words):
        if w:
            if w in prev: yield (prev[w],i)
            prev[w]=i

class Index:
    def __init__(self,lib,k):
        self.lib=lib; self.names=list(lib); self.beg=[]; self.end=[]
        words=[]; ids={}
        for seq in lib.values():
            self.beg.append(len(words))
            words.extend(ids.setdefault(w,len(ids)) for w in seq)
            self.end.extend([len(words)]*len(seq))
        self.end=np.asarray(self.end,dtype=np.int32)
        self.space=np.arange(len(words),dtype=np.int32)
        a=self.a=np.array(words,dtype=np.int32)
        self.pos={d:np.flatnonzero(a[d:]==a[:-d]).astype(np.int32) for d in range(1,k)}
        self.scores=np.zeros(len(words),dtype=np.int16)
        self.valid={}
    def where(self,x):
        j=bisect_right(self.beg,x)-1
        return self.names[j],int(x-self.beg[j])
    def rank(self,q,n):
        # A vote for every offset that fulfils an equality, even if plaintext
        # used more than one ciphertext form. No candidate spans two sources.
        eq=list(links(q)); v=self.scores
        v.fill(0)
        for i,j in eq:
            p=self.pos[j-i]; v[p[np.searchsorted(p,i):]-i]+=1
        if n not in self.valid: self.valid[n]=self.space[self.end-self.space<n]
        v[self.valid[n]]=-1
        m=int(v.max(initial=-1))
        if m<=0: return None
        best=None
        for start in np.flatnonzero(v==m):
            start=int(start)
            rev=sum(bool(q[i] and q[j] and q[i]!=q[j]) for i,j in links(self.a[start:start+len(q)]+1))
            if best is None or rev<best[0]: best=rev,start
            if rev==0: break
        name,off=self.where(best[1])
        return name,off,m,len(eq),best[0]

def forecast(q,t,k):
    counts=defaultdict(Counter)
    for a,b in zip(q[:k],t[:k]):
        if a: counts[a][b]+=1
    key={a:c.most_common(1)[0][0] for a,c in counts.items()}
    hits=sum(key[a]==b for a,b in zip(q[k:],t[k:]) if a in key)
    return hits,sum(a in key for a in q[k:]),key

def identify(index,q,n):
    k=n*7//10
    fit=index.rank(q[:k],n)
    res=dict(n=n,k=k,source='',start=-1,hits=0,links=0,reverse=-1,correct=0,available=0,accept=0,extra_ok=0,extra_n=0,transfer=0)
    if fit is None: return res
    name,off,m,num,rev=fit
    t=index.lib[name][off:off+len(q)]
    h,a,_=forecast(q[:n],t[:n],k)
    accept=int(m>=4 and 5*m>=3*num and h>=3 and 4*h>=3*a)
    x,y,_=forecast(q,t,n) if len(q)==len(t)==n+32 else (0,0,{})
    res.update(source=name,start=off,hits=m,links=num,reverse=rev,correct=h,available=a,accept=accept,
               extra_ok=x,extra_n=y,transfer=int(accept and x>=5 and 4*x>=3*y))
    return res

def blind():
    ix=Index(control(),120)
    samples=json.loads((BASE/'trial/blind.json').read_text())
    rows=[dict(id=r['id'],**identify(ix,r['tokens'],len(r['tokens']))) for r in samples]
    save('blind.tsv',rows)

def scan():
    import random
    ix=Index(historic(),96)
    rng=random.Random(6107)
    rows=[]; summary=[]
    for rep in range(20):
        acc=[]
        for page,lines in book('ZL').items():
            if rep:
                for _,line in lines: rng.shuffle(line)
            words,where=stream(lines)
            if len(words)<96: continue
            for i in sorted(set(range(0,len(words)-95,32))|{len(words)-96}):
                q=words[i:i+128]
                acc.append(dict(rep=rep,page=page,pos=i,locus=where[i],has32=int(len(q)==128),**identify(ix,q,96)))
        rows.extend(acc)
        summary.append(dict(rep=rep,windows=len(acc),with32=sum(r['has32'] for r in acc),max_hits=max(r['hits'] for r in acc),
                     max_correct_accepted=max((r['correct'] for r in acc if r['accept']),default=0),
                     accepted=sum(r['accept'] for r in acc),transferred=sum(r['transfer'] for r in acc)))
        print(summary[-1],flush=True)
    save('transfer.tsv',rows)
    save('shuffles.tsv',summary)

if __name__=='__main__':
    import sys
    {'blind':blind,'scan':scan}[sys.argv[1]]()
