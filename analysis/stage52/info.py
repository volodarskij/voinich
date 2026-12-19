from pathlib import Path
import numpy as np,sys,csv,random,zlib,re,math
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv52 import read
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def corpus(b):
    rows=read(b)
    seq=[];runs=[];prev=None
    for r in rows:
        for part in ' '.join(w or '#' for w in r.words).split('#'):
            if part.strip():seq.append((r,part.split()))
        if r.kind not in ('P0','P1') or not all(r.words):
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(r)
        prev=None if r.end else r.p
    return seq,[g for g in runs if len(g)>=3]
def lz(s):
    d={};k=0
    for c in s:
        v=(k<<8)|c
        if v in d:k=d[v]
        else:
            d[v]=len(d)+1
            k=0
    return len(d)+int(k!=0)
def comp(s):
    return [lz(s),len(zlib.compress(s,9))]
def stream(words):return (chr(10)+'\n'.join(' '.join(w) for w in words)+'\n').encode()
def grams(s):return np.bincount(np.frombuffer(s,dtype=np.uint8)[:-1].astype(int)*256+np.frombuffer(s,dtype=np.uint8)[1:],minlength=65536)
def compress():
    out=table("compression"+"".join(sys.argv[1:])+".tsv",'book control metric bytes original mean sd delta_percent p_lower')
    rng=random.Random(52)
    for book in (sys.argv[1:] or ["ZL","IT"]):
        rng=random.Random(52)
        seq,runs=corpus(book)
        allw=[w for r,w in seq]
        print(book,len(seq),sum(map(len,allw)),len(runs),sum(map(len,runs)))
        for mode in ['chars','words','edges','lines']:
            ref=stream([r.words for g in runs for r in g] if mode=='lines' else allw)
            obs=comp(ref)
            sims=[]
            for j in range(99):
                if mode=='lines':
                    shuffled=[r.words for g in runs for r in rng.sample(g,len(g))]
                elif mode=='chars':
                    shuffled=[]
                    for w in allw:
                        a=list(' '.join(w));rng.shuffle(a)
                        shuffled.append([''.join(a)])
                else:
                    shuffled=[]
                    for w in allw:
                        if mode=='edges':
                            a=w[1:-1];rng.shuffle(a)
                            shuffled.append(w[:1]+a+w[-1:] if len(w)>1 else w)
                        else:
                            a=w[:];rng.shuffle(a);shuffled.append(a)
                s=stream(shuffled)
                assert len(s)==len(ref)
                if mode in ('edges','lines'):assert np.array_equal(grams(s),grams(ref))
                sims.append(comp(s))
            for name,v,y in zip(['LZ78','deflate'],obs,np.array(sims).T):
                row=[book,mode,name,len(ref),v,y.mean(),y.std(),100*(y.mean()-v)/y.mean(),(1+sum(y<=v))/100]
                out.writerow(row)
                print(*row)
if __name__=='__main__':compress()
