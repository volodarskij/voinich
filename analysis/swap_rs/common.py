"""One group per letter. An inversion is measured on the whole preceding P line."""
from pathlib import Path
import csv, sys, re, json, hashlib, bisect
from functools import lru_cache
from collections import defaultdict, Counter
import numpy as np
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'sha_meaning'))
from reading import west, read
from scan import SOURCE, words
ALPH='abcdefghiklmnopqrstuxyz'
N=len(ALPH)
def shift(c,d):return ALPH[(ALPH.index(c)+d)%N]
def delta(a,b):return (ALPH.index(b)-ALPH.index(a)+N//2)%N-N//2
def write(name, cols, rows):
    with (ROOT/name).open('w',encoding='utf-8',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(cols.split());out.writerows(rows)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

@lru_cache(None)
def latin():
    # Keep offsets as in the original normalized strings, with w replaced by #.
    return {k:[w.replace('w','#') for w in ws] for k,ws in west().items() if k!='Dante'}

def tags(lines, breaks=None):
    """For each word: position of previous AB, current BA, and the role of each token."""
    prev={}; events=[]; roles=[]; flat=[]
    for i,line in enumerate(lines):
        start=len(flat);flat.extend(line);roles.extend([(0,0)]*len(line))
        here=defaultdict(list)
        for j,(b,a) in enumerate(zip(line,line[1:])):
            if not (a and b and a!=b) or (breaks and j in breaks[i]): continue
            p=start+j
            here[b,a].append(p)
            if (a,b) in prev:
                events.extend((x,p) for x in prev[a,b])
                roles[p]=(1,roles[p][1]);roles[p+1]=(roles[p+1][0],1)
        prev=here
    return flat,roles,events

def effects(flat,roles,rule):
    state=defaultdict(int)
    out=[]
    for w,(l,r) in zip(flat,roles):
        a,b,carry=rule
        d=l*a+r*b
        if carry:
            state[w]+=d
            d=state[w]
        out.append(d%N)
    return out

RULES={'plain':(0,0,False),'rs':(1,0,False),'unit':(1,-1,False),
       'flip':(1,-3,False),'state':(1,-3,True)}

def constraints(flat,fx):
    # Current letter minus previous occurrence (mod 23).
    latest={};links=[]
    for j,w in enumerate(flat):
        if not w:continue
        if w in latest:
            i=latest[w]
            links.append((i,j,(fx[j]-fx[i])%N))
        latest[w]=j
    return links

def starts(mask):
    while mask:
        bit=mask&-mask
        yield bit.bit_length()-1
        mask^=bit

class Index:
    """One bit per possible starting position. A mask never crosses a #."""
    def __init__(self, corpus):
        self.offset=[];self.keys=[];text=[]
        i=0
        for k,t in corpus.items():
            self.keys.append(k);self.offset.append(i)
            text.append(t+'#');i+=len(t)+1
        self.s=''.join(text)
        assert not set(self.s)-set(ALPH+'#')
        self.arr=np.full(128,-100,dtype=np.int16)
        for k,a in enumerate(ALPH):self.arr[ord(a)]=k
        self.arr=self.arr[np.frombuffer(self.s.encode('ascii'),dtype=np.uint8)]
        self.sep=np.cumsum(np.r_[0,(self.arr<0)],dtype=np.int32)
    @staticmethod
    def bits(v):return int.from_bytes(np.packbits(v,bitorder='little'),'little')
    @lru_cache(8)
    def valid(self,n):
        return self.bits(self.sep[n:]==self.sep[:-n])
    @lru_cache(180)
    def compare(self,gap,d):
        a=self.arr[gap:];b=self.arr[:-gap]
        if not d:return self.bits(a==b)
        x=a-b
        return self.bits((x==d)|(x==d-N))
    def query(self,n,links):
        hits=self.valid(n)
        for i,j,d in links:
            hits &= self.compare(j-i,d)>>i
            if not hits:break
        return hits
    def where(self,i):
        k=bisect.bisect_right(self.offset,i)-1
        return self.keys[k],i-self.offset[k]

def verify():
    import random
    assert shift('r',1)=='s' and shift('o',-3)=='l' and shift('z',1)=='a'
    assert tags([['ab','cd','ef'],['ef','cd','ab']])[1][-3:]==[(1,0),(1,1),(0,1)]
    assert not tags([['ab','cd'],['cd','ab']],[{0},set()])[2]
    rng=random.Random(8417)
    s=''.join(rng.choices('lastir#',weights=[3]*6+[1],k=257))
    bank=Index({'test':s})
    for _ in range(160):
        n=rng.randrange(2,68)
        flat=rng.choices('abcdefg',k=n)
        fx=rng.choices([0,1,20],k=n)
        links=constraints(flat,fx)[:rng.randrange(6)]
        expected=[k for k in range(len(s)-n+1) if '#' not in s[k:k+n]
            and all(shift(s[k+i],d)==s[k+j] for i,j,d in links)]
        assert list(starts(bank.query(n,links)))==expected
    print('160 index tests OK')
if __name__=='__main__':verify()
