from pathlib import Path
import sys, csv, re
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read,FILES
abc=' _oeaydiklrtnqshcpfmg'
code={c:f'{i:05b}' for i,c in enumerate(abc)}
def encode(s):return ''.join(map(code.get,s))
def table(name,header):
    t=csv.writer((D/(name+'.tsv')).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(header.split())
    return t
table('code','char bits').writerows(zip(['SPACE','UNKNOWN']+list(abc[2:]),code.values()))
W=table('words','book address slot word bits')
L=table('lines','book address kind text bits original_utf8_bits')
R=table('results','book unit metric pairs observed null_mean null_sd p_two')
def test(book,unit,groups):
    groups=[g for g in groups if len(g)>=3]
    x=sum(groups,[])
    n=len(x)
    starts=np.repeat(np.cumsum([0]+list(map(len,groups[:-1]))),list(map(len,groups)))
    idx=np.where(starts[1:]==starts[:-1])[0]
    a=np.array([ord(s[0]) for s in x])
    b=np.array([ord(s[-1]) for s in x])
    par=np.array([encode(s).count('1')%2 for s in x])
    length=np.array(list(map(len,x)))
    mat=np.array([list(s.ljust(maxlen)) for s in x]) if unit=='words' else None
    def score(order):
        i,j=order[idx],order[idx+1]
        z=[(v[i]==v[j]).mean() for v in (a,b,par)]
        if mat is not None:
            k=length[i]==length[j]
            diff=(mat[i[k]]!=mat[j[k]]).sum(1)
            z.extend([(diff==d).sum()/len(i) for d in (0,1)])
        return z
    rng=np.random.default_rng(411)
    obs=score(np.arange(n))
    sims=np.array([score(np.argsort(starts+rng.random(n))) for _ in range(999)])
    for name,v,y in zip('first last parity identical one_sub'.split(),obs,sims.T):
        p=min(1,2*(1+min(sum(y>=v),sum(y<=v)))/1000)
        print(book,unit,name,len(idx),*(round(float(f),5) for f in (v,y.mean(),p)))
        R.writerow([book,unit,name,len(idx),v,y.mean(),y.std(),p])
for book in FILES:
    rows=read(book)
    raw=[s for s in FILES[book].read_text().splitlines() if re.match(r'^<f\d+[rv]\d?\.\d+,...>',s)]
    groups=[]; pages=[]; prev=None
    for r,s in zip(rows,raw,strict=True):
        t=' '.join(w or '_' for w in r.words)
        bits=encode(t)
        assert ''.join(abc[int(bits[i:i+5],2)] for i in range(0,len(bits),5))==t
        L.writerow([book,r.name,r.kind,t,bits,''.join(f'{u:08b}' for u in s.encode())])
        for i,w in enumerate(r.words,1):W.writerow([book,r.name,i,w or '_',encode(w or '_')])
        if r.kind not in ('P0','P1') or not all(r.words):
            prev=None
            continue
        groups.append(r.words)
        if prev!=r.p:pages.append([])
        pages[-1].append(t)
        prev=r.p
    words=[w for r in rows for w in r.words]
    print(book,len(rows),len(words),words.count(''),len(set(words)-{''}))
    maxlen=max(map(len,words))
    test(book,'words',groups)
    test(book,'lines',pages)
    runs=[]; prev=None
    for r in rows:
        if r.kind not in ('P0','P1') or not all(r.words):
            prev=None
            continue
        if prev!=r.p or r.start:runs.append([])
        runs[-1].append(' '.join(r.words))
        prev=None if r.end else r.p
    test(book,'inside', [g[1:-1] for g in runs])
    for lag in range(1,6):
        pairs=[(u[0],v[0]) for g in runs if len(g)>=8 for u,v in zip(g[1:-1],g[1+lag:-1])]
        print(book,lag,len(pairs),sum(u==v for u,v in pairs)/len(pairs))
    from collections import Counter
    for label,seq in [('words',groups),('lines',pages)]:
        delta=np.zeros((len(abc),len(abc)))
        for g in seq:
            if len(g)<3:continue
            ids=[abc.index(s[0]) for s in g]
            for i,j in zip(ids,ids[1:]):delta[i,j]+=1
            c=Counter(ids)
            for i in c:
                for j in c:delta[i,j]-=c[i]*(c[j]-(i==j))/len(g)
        rng=np.random.default_rng(413)
        pop=np.array([i.bit_count() for i in range(32)])
        def distance(z):return (delta*pop[z[:,None]^z]).sum()/sum(len(g)-1 for g in seq if len(g)>=3)
        ds=[distance(np.r_[0,1,rng.permutation(np.arange(2,32))[:len(abc)-2]]) for _ in range(1000)]
        print(book,label,'Hamming',distance(np.arange(len(abc))),sum(np.sign(ds)==np.sign(distance(np.arange(len(abc))))))
