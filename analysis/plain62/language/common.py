import os
for lib in ['OMP','OPENBLAS','MKL','NUMEXPR']:
    os.environ[lib+'_NUM_THREADS']='1'
from pathlib import Path
import numpy as np
from unittest.mock import patch
import csv, json, random, re, unicodedata, sys, itertools
from collections import Counter
import math
sys.path.insert(0,'../../stage61')
import corpus61 as corpus
from functools import lru_cache

EVA='oeaydiklrtnqshcpfmg'
ABC='abcdefghilmnopqrstu'
K=len(ABC)
assert len(EVA)==K==19
CASES=('ms','shuffle','hidden_la','hidden_it')
LANGS=('la','it')
QUIRES=('ACEGM','BDFHIJNOQS','T')


def words(s):
    t=''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
    return re.findall('[a-z]+',t.translate(str.maketrans(dict(j='i',v='u',w='u',k='c',y='i',z='s',x='cs'))))


def encode(s,abc):
    table=bytes.maketrans(abc.encode(),bytes(range(K)))
    return np.frombuffer(s.encode().translate(table),dtype=np.uint8).astype(np.int32)


def ids(seq,n):
    if len(seq)<n:
        return np.empty(0,np.int32)
    result=seq[:len(seq)-n+1].copy()
    for i in range(1,n):
        result*=K
        result+=seq[i:len(seq)-n+1+i]
    return result


@lru_cache(None)
def corpora():
    with patch.object(corpus,'save'):
        books=corpus.historic()
    macer=[]; la=[]
    for title,book in books.items():
        w=words(' '.join(book))
        if title.startswith('macer-'):
            macer.extend(w)
        else:
            la.append(w)
    dan=(corpus.PROJECT/'data/ref/italian.txt').read_text()
    dan=dan[dan.index('Nel mezzo del cammin'):dan.index('*** END OF')]
    dan=re.sub(r'(?im)^[ \t]*(?:canto [ivxlc]+\.?|purgatorio|paradiso)[ \t]*$','',dan)
    italian=words(dan)
    n=0
    for i,w in enumerate(italian):
        n+=len(w)
        if n>=50000:
            break
    return {'la':la,'it':[italian[i+1:]]},{'la':macer,'it':italian[:i+1]}


@lru_cache(None)
def model(lang):
    refs=corpora()[0][lang]
    vocabulary=Counter(itertools.chain.from_iterable(refs))
    pages=[encode(''.join(book),ABC) for book in refs]
    assert all(seq.max()<K for seq in pages)
    prob=np.full(K,1/K)
    for n,prior in enumerate((2,5,10,15,20),1):
        count=np.bincount(np.concatenate([ids(s,n) for s in pages]),minlength=K**n)
        if n==1:
            raw=count+prior*prob
        else:
            raw=count+prior*np.tile(prob,K)
        prob=raw/np.repeat(raw.reshape(-1,K).sum(axis=1),K)
        if n==3:
            train=' '.join(map(str,np.log2(prob).tolist()))+'\n'
    return train,-np.log2(prob),vocabulary


def shuffle(lines,rng):
    out=[]
    for page,name,ws,true in lines:
        new=[]
        for valid,g in itertools.groupby(ws,key=bool):
            sub=list(g)
            if valid:
                rng.shuffle(sub)
            new+=sub
        out.append((page,name,new,true))
    return out


@lru_cache(None)
def sample(case):
    hidden=case.startswith('hidden')
    seed=6220+CASES.index(case)
    rng=random.Random(seed)
    enc={}
    if hidden:
        lang=case[-2:]
        enc=dict(zip(ABC,rng.sample(EVA,K)))
        source=''.join(corpora()[1][lang])
        data=iter(source)
    parts=[[] for _ in QUIRES]
    for row in corpus.iv.read('ZL'):
        if not row.kind.startswith('P'):
            continue
        part=next(j for j,qs in enumerate(QUIRES) if row.q in qs)
        line=[]; actual=[]
        for w in row.words:
            if w and hidden:
                c=next(data)
                w=enc[c]+w[1:] if lang=='la' else w[:-1]+enc[c]
                actual.append(c)
            else:
                actual.append('')
            line.append(w)
        parts[part].append((row.p,row.name,line,actual))
    if case=='shuffle':
        parts=[shuffle(p,rng) for p in parts]
    return parts,enc


def prefix(w,s):
    j=0
    while j<min(len(w),len(s)) and w[j]==s[j]:
        j+=1
    return w[j:j+1]


RULES={
    'first':lambda w,p,i,j,s,t,f:w[:1],
    'second':lambda w,p,i,j,s,t,f:w[1:2],
    'third':lambda w,p,i,j,s,t,f:w[2:3],
    'penult':lambda w,p,i,j,s,t,f:w[-2:-1],
    'last':lambda w,p,i,j,s,t,f:w[-1],
    'midL':lambda w,p,i,j,s,t,f:w[(len(w)-1)//2],
    'midR':lambda w,p,i,j,s,t,f:w[len(w)//2],
    'ends':lambda w,p,i,j,s,t,f:w[0]+w[1:][-1:],
    'wordOdd':lambda w,p,i,j,s,t,f:w[::2],
    'wordEven':lambda w,p,i,j,s,t,f:w[1::2],
    'flowOdd':lambda w,p,i,j,s,t,f:w[s%2::2],
    'flowEven':lambda w,p,i,j,s,t,f:w[1-s%2::2],
    'rowOdd':lambda w,p,i,j,s,t,f:w[t%2::2],
    'rowEven':lambda w,p,i,j,s,t,f:w[1-t%2::2],
    'oddWords':lambda w,p,i,j,s,t,f:w if i%2==0 else '',
    'evenWords':lambda w,p,i,j,s,t,f:w if i%2==1 else '',
    'all':lambda w,p,i,j,s,t,f:w,
    'collapse':lambda w,p,i,j,s,t,f:''.join(x for x,_ in itertools.groupby(w)),
    'dropE':lambda w,p,i,j,s,t,f:w.replace('e',''),
    'dropI':lambda w,p,i,j,s,t,f:w.replace('i',''),
    'dropO':lambda w,p,i,j,s,t,f:w.replace('o',''),
    'dropEIO':lambda w,p,i,j,s,t,f:re.sub('[eio]','',w),
    'after':lambda w,p,i,j,s,t,f:w.lstrip('qody')[:1],
    'rare':lambda w,p,i,j,s,t,f:min(w,key=lambda x:f[x]),
    'unique':lambda w,p,i,j,s,t,f:next((c for c in w if w.count(c)==1),''),
    'change':lambda w,p,i,j,s,t,f:prefix(w,p),
    'new':lambda w,p,i,j,s,t,f:next((c for c in w if c not in p),''),
    'cycle':lambda w,p,i,j,s,t,f:w[j%len(w)]
}


def extract(lines,rule,freq):
    fn=RULES[rule]
    prevpage=None
    prev=''
    seq=[];parts=[]; origin=[]; pos=[]
    i=s=0
    for page,label,row,gold in lines:
        t=j=0
        for n,w in enumerate(row):
            if page!=prevpage or not w:
                if parts:
                    seq.append((''.join(parts),pos,''.join(origin)))
                parts=[];pos=[];origin=[]
                i=s=0
                prev=''
                prevpage=page
                if not w:
                    t=j=0
                    continue
            b=fn(w,prev,i,j,s,t,freq)
            if b:
                parts.append(b)
                pos.append((label,n+1,w,b))
                origin.append(gold[n])
            i+=1;j+=1;s+=len(w);t+=len(w)
            prev=w
    if parts:
        seq.append((''.join(parts),pos,''.join(origin)))
    return seq


def score(flow,loss):
    vals=np.concatenate([ids(s,5) for s in flow])
    n=len(vals)
    p=np.bincount(vals%K,minlength=K)/n
    positive=p[p>0]
    h0=-float(positive@np.log2(positive))
    h5=float(loss[vals].mean())
    return dict(n=n,h0=h0,h5=h5,gain=h0-h5)


def freqs(case):
    return Counter(''.join(w for _,_,ws,_ in sample(case)[0][0] for w in ws))


def write(rows,path):
    with open(path,'w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
