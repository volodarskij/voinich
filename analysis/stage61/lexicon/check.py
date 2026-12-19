from pathlib import Path
import sys
sys.path[:0]=['..','../inverse']
from unittest.mock import patch
import corpus61 as c
from run import P,rows,flat,null,co,it,random,json,unicodedata,re
from functools import lru_cache

alpha=tuple('abcdefghiklmnopqrstuxyz')+('er','um','qu','is','nt','it')
assert len(alpha)==29 and len(set(alpha))==29
num={a:i for i,a in enumerate(alpha)}
def normalize(w):
    s=''.join(a for a in unicodedata.normalize('NFKD',w.lower()) if not unicodedata.combining(a))
    return s.replace('j','i').replace('v','u').replace('w','uu')
def encode(w):
    for i,pair in enumerate(alpha[23:]):
        w=w.replace(pair,str(i))
    return tuple(num[x] if not x.isdigit() else 23+int(x) for x in w)
def shape(w):return tuple(w.index(c) for c in w)
def name(w):return ''.join(w)
def translation(w,k):return ''.join(alpha[k[a]] for a in w)
def setup():
    with patch.object(c,'save'):
        books=c.historic()
    macer=[];other=[]
    for title,book in books.items():
        d=macer if title.startswith('macer-') else other
        for word in map(normalize,book):
            if re.fullmatch('[a-z]+',word):d.append(word)
    return macer,other

dictionary=co.defaultdict(list)
@lru_cache(None)
def options(pattern,seen,new):
    d={}
    for word in dictionary[pattern]:
        index=tuple(word[i] for i in seen)
        d[index]=d.get(index,0)|(1<<word[new])
    return d

class Limit(Exception):pass

def solve(words,limit=250000):
    syms=sorted(set(it.chain.from_iterable(words)))
    plan=[]
    used=set()
    # Static ordering, prefer finishing incomplete words.
    while len(used)<len(syms):
        def priority(s):
            return sum((0.05 if used and not set(w)&used else 1.) * 2**(8-len(set(w)-used)) for w in words if s in w)
        s=max((x for x in syms if x not in used),key=priority)
        tests=[]
        for w in words:
            if s not in w:continue
            inds=tuple(i for i,x in enumerate(w) if x in used)
            tests.append((tuple(w[i] for i in inds),options(shape(w),inds,w.index(s))))
        tests.sort(key=lambda t:-len(t[0]))
        plan.append((s,tests))
        used.add(s)
    k={}
    visits=0
    def dfs(i,free):
        nonlocal visits
        if i==len(plan):return True
        visits+=1
        if visits>limit:raise Limit()
        s,tests=plan[i]
        possible=free
        for args,tab in tests:
            possible &= tab.get(tuple(k[a] for a in args),0)
            if not possible:return False
        while possible:
            bit=possible&-possible
            possible^=bit
            k[s]=bit.bit_length()-1
            if dfs(i+1,free^bit):return True
        return False
    ans=dfs(0,(1<<29)-1)
    if ans:
        assert len(set(k.values()))==len(k)
        assert all(tuple(k[x] for x in w) in dictionary[shape(w)] for w in words)
    return (dict(k) if ans else None),visits

def top(data):
    d=co.Counter(data)
    return dict(sorted(d.items(),key=lambda x:(-x[1],x[0]))[:50])

def init():
    data=list(map(rows,json.loads(P.read_text())))
    ms=flat(data[0])+flat(data[1])
    bad=null(data)
    fake=flat(bad[0])+flat(bad[1])
    mac,other=setup()
    d=set(mac+other)
    for s in sorted(d):
        w=encode(s)
        dictionary[shape(w)].append(w)
    symbols=sorted(set(it.chain.from_iterable(flat(data[0]))))
    alphabet=random.Random(6161).sample(symbols,29)
    enc=[tuple(alphabet[i] for i in encode(w)) for w in mac]
    truth={a:i for i,a in enumerate(alphabet)}
    return top(ms),top(fake),top(enc),truth,set(other),d

if __name__=='__main__':
    samples=init()
    for words in samples[:2]:
        print(' '.join(map(name,words)))
        for n in (10,15,20,25,30,40,50):
            try:
                ans,nodes=solve(list(words)[:n])
                print(n,bool(ans),nodes,flush=True)
            except Limit:print(n,'limit',flush=True)
