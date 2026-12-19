"""f1r. Exact shifted-alphabet matches. Work over the field of order 23.
Eliminate the initial offset and slope with two known positions. The remaining
residues identify the shape. A bit set stores every possible slope of the Latin
words in that shape. Rotate this set by the slope of the manuscript group.
"""
from core import *
from bank import load,hold,alphabet
import numpy as np
from functools import lru_cache
import sys
ABC=alphabet
P=len(ABC);assert P==23
ALL=(1<<P)-1
CORE=dict(d='a',a='b',r='c',o='e',n='g',ch='i',y='k',l='l',f='o',s='p',p='s',t='x',c='h')
WEAK={k:v for k,v in CORE.items() if k in ('d','a','r','o','ch','l','s')}
MODES={'an':(CORE|{'an':'d','in':'f'},'an'),'ain':(CORE|{'ain':'d','in':'f'},'ain'),
       'aiin':(CORE|{'aiin':'d','in':'f'},'aiin'),'no_d':(CORE|{'in':'f'},''),
       'no_minims':(CORE,''),'weak':(WEAK,'')}
@lru_cache(None)
def cut(w,m):
    tab,seq=MODES[m]
    more=([seq] if seq else [])+(['in'] if 'in' in tab else [])
    return ''.join(tab.get(a,'?') for a in re.findall('|'.join(['c[ktfp]h','sh','ch']+more+['.']),w))
def records(ed):
    for a,(k,raw,s) in data(ed).items():
        if not k.startswith('P'):continue
        for i,w in enumerate(re.split('[.,]',s.strip('.,')),1):
            if re.fullmatch('[oeaydiklrtnqshcpfmg]+',w):
                yield a,i,w,int(not a.startswith('f1r.'))
def dataset(ed,m):
    words={};cnt=[];address=[]
    for a,i,w,test in records(ed):
        code=cut(w,m)
        if not (4<=len(code)<=12 and len(code)-code.count('?')>=4):continue
        if w not in words:
            words[w]=len(cnt);cnt.append([0,0]);address.append([a,i])
        cnt[words[w]][test]+=1
    return list(words),np.array(cnt),address
def array(words):
    return np.array([[ABC.find(c) for c in w] for w in words],dtype=np.int16)
def affine(t,j):
    # t shape ...,k, with known positions j.
    z=t.astype(np.int16,copy=False)
    m=((z[...,1]-z[...,0])*pow(int(j[1]-j[0]),-1,P))%P
    h=(z[...,2:]-z[...,0,None]-m[...,None]*(j[2:]-j[0]))%P
    key=h@(P**np.arange(len(j)-2,dtype=np.int64))
    return key,m.astype(np.int64)
class Bank:
    def __init__(self):
        d=load()
        self.words={};self.cipher={};self.ctrl={}
        for n in range(4,13):
            train=sorted(set(w for k,t in d.items() if k not in hold for w in t if len(w)==n))
            test=[w for k,t in d.items() if k in hold for w in t if len(w)==n]
            outside=sorted(set(test)-set(train))
            self.words[n]=train+outside
            self.cipher[n]=array(train+outside),len(train)
            self.ctrl[n]=array(test)
    @lru_cache(None)
    def index(self,n,pos):
        j=np.array(pos,dtype=np.int16)
        t,nt=self.cipher[n]
        u,b=affine(t[:,j],j)
        first,inv=np.unique(u,return_inverse=True)
        s=np.zeros((len(first)+1,2),dtype=np.int64)
        np.bitwise_or.at(s[:,0],inv,1<<b)
        np.bitwise_or.at(s[:,1],inv[:nt],1<<b[:nt])
        return np.append(first,2**62),s
    def lookup(self,n,pos,t):
        j=np.array(pos,dtype=np.int16)
        keys,vals=self.index(n,pos)
        u,b=affine(t,j)
        f=np.searchsorted(keys,u)
        masks=vals[np.where(keys[f]==u,f,-1)]
        return ((masks>>b[...,None])|(masks<<(P-b[...,None])))&ALL
    def plain(self,n,pos,t,subset=0):
        j=np.array(pos,dtype=np.int16)
        def vals(x):return ''.join(ABC[z] for z in x)
        a,m=affine(t,j)
        r,n0=self.cipher[n];r=r[:n0] if subset else r
        q,b=affine(r[:,j],j)
        return [(int((b[k]-m)%P),int((r[k,j[0]]-t[0]-(b[k]-m)*j[0])%P),vals(r[k]))
                for k in np.flatnonzero(q==a)]
def groups(codes):
    by=defaultdict(list)
    for i,c in enumerate(codes):by[len(c),tuple(k for k,l in enumerate(c) if l!='?')].append(i)
    for (n,pos),ids in by.items():
        x=np.array(ids)
        d=array([''.join(codes[h][k] for k in pos) for h in ids])
        yield n,pos,x,d
def lookup(b,n,pos,units):
    a=b.lookup(n,pos,units)
    r=b.lookup(n,tuple(n-i-1 for i in pos[::-1]),units[...,::-1])
    return np.stack((a,r),axis=-2)
def matches(b,codes):
    result=np.zeros((len(codes),2,2),dtype=np.int64)
    for n,pos,ids,arr in groups(codes):result[ids]=lookup(b,n,pos,arr)
    return result
def bits(m):
    return ((m[...,None]>>np.arange(P,dtype=np.int64))&1).astype(np.int32)
def best(matrix):
    i,j=np.unravel_index(matrix.argmax(),matrix.shape)
    return i,j,matrix[i,j]
def choice(matrix):
    i,j,n=best(matrix)
    return [int(i),int(j),int(n),int((matrix==n).sum())]
def candidates(b,c):
    n=len(c);t=[]
    for r,s in enumerate([c,c[::-1]]):
        pos=tuple(k for k,l in enumerate(s) if l!='?')
        arr=array([s.replace('?','')])[0]
        for k,a,w in b.plain(n,pos,arr):t.append((r,k,a,w))
    return t
def results(b):
    summary=[];agg=[];details=[];ex=[];common=[]
    for ed in FILES:
        allwords=Counter(w for a,i,w,test in records(ed) if test)
        examples={}
        for a,i,w,test in records(ed):examples.setdefault(w,a)
        failures=[]
        for m in MODES:
            words,cnt,sites=dataset(ed,m)
            codes=[cut(w,m) for w in words]
            mat=matches(b,codes)
            for dictionary in [0,1]:
                masks=mat[:,:,dictionary]
                sums=bits(masks).reshape((len(masks),-1)).T@cnt
                first=sums[:,0].reshape((2,P));test=sums[:,1].reshape((2,P))
                high=choice(first);other=choice(test);i,k=high[:2]
                for r in range(2):
                    for step in range(P):
                        details.append((ed,m,dictionary,r,step,first[r,step],test[r,step]))
                yes=(masks!=0).any(1)
                summary.append((ed,m,dictionary,cnt[:,0].sum(),*high,cnt[:,1].sum(),test[i,k],
                       *other,cnt[yes,1].sum(),cnt[~yes,1].sum(),test[0,0],test[0,1],test[0,-1]))
                if dictionary==0:
                    failures.append({w for h,w in enumerate(words) if not yes[h]})
                    for h,w in enumerate(words):
                        agg.append((ed,m,w,codes[h],*sites[h],*cnt[h],int(yes[h]),*masks[h]))
                    if m=='an':
                        sel=[h for h in range(len(words)) if cnt[h,0]]
                        for h in sel:
                            c=codes[h];sol=candidates(b,c)
                            assert bool(sol)==bool(yes[h])
                            for r in [0,1]:assert sum(1<<int(u) for u in set(k0 for r0,k0,a0,g0 in sol if r0==r))==int(masks[h,r])
                            hit=[s for r,u,t,s in sol if r==i and u==k]
                            ex.append((ed,*sites[h],words[h],c,*cnt[h],i,k,len(sol),len(hit),' '.join(hit[:50])))
        for t in (3,5,6):
            no=set.intersection(*failures[:t])
            for w in sorted(no,key=lambda w:(-allwords[w],w)):
                sample=examples[w]
                common.append((ed,t,w,allwords[w],sample,' '.join(cut(w,m) for m in list(MODES)[:t])))
        print('tables',ed,flush=True)
    write('wheel_summary.tsv','edition mode reduced n1 rev step hit1 ties1 n2 transfer top_rev top_step top ties2 any impossible static plus minus',summary)
    write('wheel_sweep.tsv','edition mode reduced reverse step f1r other',details)
    write('wheel_words.tsv','edition mode EVA skeleton first index f1r rest possible forward_mask reverse_mask',agg)
    write('wheel_first.tsv','edition first index EVA skeleton f1r rest rev step n_any n_selected selected',ex)
    write('wheel_impossible.tsv','edition variants EVA rest first skeletons',common)
if __name__=='__main__':results(Bank())
