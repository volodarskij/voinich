"""Blind channel search; ordinals 0..7 are zero based, -1 is last."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations, islice
from random import Random
import json
import string
import sys
import math

BASE = Path(__file__).resolve().parent
TRAIN = 20
ALPHABET = string.ascii_uppercase + ' '
IDS = [f'{i:02d}' for i in range(1,25)]

def load(num, n=TRAIN):
    with open(BASE.parent / 'public' / f'{num}.txt') as f:
        rows = [line.strip().split() for line in islice(f,n*8)]
    assert len(rows)==n*8 and all(len(row)==8 for row in rows)
    return rows

def pack(values):
    return int(''.join(map(str,map(int,values)))[::-1],2)

def unpack(b,n):
    return f'{b:0{8*n}b}'[::-1]

def decode(b,n):
    bits = unpack(b,n)
    return ''.join(chr(int(bits[i:i+8],2)) for i in range(0,n*8,8))

def check(b,n):
    return all(c in ALPHABET for c in decode(b,n))

def gram(rows):
    chars = ''.join(''.join(w) for w in rows)
    return ''.join(sorted(set(chars)))

def colfeatures(rows, abc):
    """Emit integer columns for a data set."""
    concat = [''.join(row) for row in rows]
    words = list(zip(*rows))
    lens = [list(map(len,row)) for row in rows]
    for f in (min,max,sum):
        yield f'{f.__name__}len',[f(s) for s in lens]
    yield 'nwords', [len(set(row)) for row in rows]
    yield 'nchars', [len(set(row)) for row in concat]
    yield 'nlengths', [len(set(row)) for row in lens]
    yield 'nfirst', [len(set(w[0] for w in row)) for row in rows]
    yield 'nlast', [len(set(w[-1] for w in row)) for row in rows]
    for idx,ws in [('all',concat),('initial',[''.join(w[0] for w in row) for row in rows]),('final',[''.join(w[-1] for w in row) for row in rows]),*enumerate(words)]:
        if idx != 'all':
            yield f'len({idx})',list(map(len,ws))
        yield f'sumord({idx})',[sum(map(ord,w)) for w in ws]
        yield f'unique({idx})',[len(set(w)) for w in ws]
        for c in abc:
            yield f'n{c}({idx})', [w.count(c) for w in ws]
        for cls in ('aeiou','aeiouy','ai','ey','oy','ktpf','chk','ch','dy','in','ii','qo','ol','aiin','edy'):
            if cls in ('aeiou','aeiouy','ai','ey','oy','ktpf','chk'):
                yield f'n[{cls}]({idx})',[sum(c in cls for c in w) for w in ws]
            else:
                yield f'n<{cls}>({idx})',[w.count(cls) for w in ws]
        if isinstance(idx,int):
            for j in (0,-1,1,-2,2,-3):
                yield f'ord({idx},{j})', [ord(w[j]) if -len(w)<=j<len(w) else 0 for w in ws]
    for i,j in combinations(range(8),2):
        pairs = list(zip(words[i],words[j]))
        yield f'dlen({i},{j})',[len(a)-len(b) for a,b in pairs]
        yield f'lex({i},{j})',[(a>b)-(a<b) for a,b in pairs]
        for k in (0,-1):
            yield f'lex({i},{j},{k})',[(a[k]>b[k])-(a[k]<b[k]) for a,b in pairs]
        yield f'common({i},{j})',[len(set(a)&set(b)) for a,b in pairs]
        yield f'eqchars({i},{j})',[sum(u==v for u,v in zip(a,b)) for a,b in pairs]
    for what,f in (('len',len),('lex',str),('first',lambda w:w[0]),('last',lambda w:w[-1])):
        vals = [list(map(f,row)) for row in rows]
        for i in range(8):
            yield f'rank({what},{i})',[sum(x<vs[i] for x in vs) for vs in vals]
        yield f'inversions({what})',[sum(a>b for a,b in combinations(vs,2)) for vs in vals]

def features(rows, abc):
    import numpy as np
    for name,vs in colfeatures(rows,abc):
        arr = np.asarray(vs)
        lo,hi = int(arr.min()),int(arr.max())
        def make(arr):
            return int.from_bytes(np.packbits(arr,bitorder='little').tobytes(),'little')
        if hi==lo: continue
        yield f'{name}%2',make(arr%2)
        if hi-lo>2:
            yield f'{name}>>1&1',make((arr>>1)&1)
        if hi-lo>5:
            yield f'{name}>>2&1',make((arr>>2)&1)
        for k in sorted(set(vs)):
            if k>lo: yield f'{name}>={k}',make(arr>=k)
            if lo<k<hi: yield f'{name}={k}', make(arr==k)

def search(feats,n):
    m0 = ((1<<(8*n))-1)//255
    full = m0*255
    target = m0*2
    def syn(b):
        return (b&m0) | ((b^(b>>1))&(m0*2))
    match=defaultdict(list)
    unique={}
    nearest=[]
    def record(b,name):
        if check(b,n):
            match[decode(b,n)].append(name)
    for name,b in feats:
        if min(b.bit_count(),8*n-b.bit_count())<n: continue
        if b in unique or full^b in unique: continue
        unique[b]=name
        bad=syn(b)^target
        if bad==0: record(b,[name])
        if bad==m0: record(b^full,['!',name])
        dist=min(bad.bit_count(),(bad^m0).bit_count())
        if dist<=5: nearest.append((dist,name))
    # XOR pair via ASCII syndromes
    index=defaultdict(list)
    for b,name in unique.items():
        s=syn(b)
        for inv in (0,full):
            for a in index.get(s^target^(inv&m0), ()):
                record(a^b^inv,(['!'] if inv else [])+[unique[a],name])
        index[s].append(b)
    return dict(match), sorted(nearest)[:8],len(unique)

def analyze(num):
    rows = load(num)
    abc = gram(rows)
    feats = list(features(rows,abc))
    hits,near,n=search(feats,TRAIN)
    print(num,repr(abc),n,'exact',repr(hits)[:300],'near',near[:3],flush=True)
    return dict(abc=abc,hits=hits,near=near,classes=n)

if __name__=='__main__':
    data={num:analyze(num) for num in (sys.argv[1:] or IDS)}
    (BASE / 'search.json').write_text(json.dumps(data,indent=2))
