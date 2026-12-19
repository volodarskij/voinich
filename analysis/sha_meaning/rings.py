"""Do captions resemble their neighbours on the same ring?"""
from collections import defaultdict, Counter
import csv
from itertools import product
import numpy as np
from stars import BASE, table, groups, ISSUES, N
from review import corrections
from loci import info
F=['start4','start3','end3','edit01','edit1']
SCOPES=('outside','all','other_scans','order_ok','selected')


def scopes(r):
    p=r.split('.')[0]
    yield 'all'
    if p=='f72r2':
        yield 'selected'
    else:
        yield 'outside'
        if r not in ISSUES:yield 'order_ok'
        if not info(p)['service'].endswith('1006203'):yield 'other_scans'


def close(a,b):
    if len(a)>len(b):a,b=b,a
    if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))<=1
    if len(a)+1==len(b):return any(a==b[:i]+b[i+1:] for i in range(len(b)))
    return False


def related(a,b):
    if not a or not b:return [0]*len(F)
    q=close(a,b)
    return [int(len(a)>=4 and a[:4]==b[:4]),int(len(a)>=3 and a[:3]==b[:3]),
            int(len(a)>=3 and a[-3:]==b[-3:]),int(q),int(q and a!=b)]


def rings(mode):
    label={a:t.replace(' ','') for t,ls in groups(mode).items() for a in ls}
    out=defaultdict(list)
    fix=corrections()
    for r in csv.DictReader((BASE/'ray_final.tsv').open(),delimiter='\t'):
        a=r['address'];k=r['ring']
        assert len(out[k])+1==int(r['position'])
        hand=fix.get(a,int(r['hand']))
        auto=int(r['automatic'])
        out[k].append((a,label.get(a,''),hand,auto,hand if hand==auto else 0))
    assert len(out)==25
    return out


def runs(bins,loop):
    # Number of connected slots when at least one adjacent edge matches.
    n=bins.shape[1]
    if loop:bins=np.hstack([bins,bins])
    width=np.zeros(len(bins),np.uint8)
    longest=width.copy()
    for a in bins.T:
        width=(width+1)*a
        longest=np.maximum(longest,width)
    return np.minimum(n if loop else n+1,longest+(longest>0).astype(np.uint8))


def distribution(words,ctrl,rng,n):
    m=len(words)
    mx=np.array([[related(a,b) for b in words] for a in words],np.uint8)
    strata=defaultdict(list)
    for i,w in enumerate(words):
        if not w:continue
        cat=0 if ctrl=='ring' else w[:2] if ctrl=='start2' else (len(w)>5)+(len(w)>7)
        strata[cat].append(i)
    p=np.broadcast_to(np.arange(m,dtype=np.uint8),(n+1,m)).copy()
    for ii in strata.values():
        if len(ii)>1:p[1:,ii]=np.array(ii,dtype=np.uint8)[np.argsort(rng.random((n,len(ii))),axis=1)]
    for dist in [1,2]:
        if dist==2 and ctrl!='ring':continue
        q=mx[p,np.roll(p,-dist,axis=1)]
        for layout in (['cycle','open'] if dist==1 and ctrl=='ring' else ['cycle']):
            b=q[:,:m if layout=='cycle' else m-1,:]
            counts=b.sum(axis=1,dtype=np.int16).T
            for key,vals in zip(F,counts):yield layout,dist,key,vals
            if dist==1:
                yield layout,dist,'series4',runs(b[:,:,0],layout=='cycle').astype(np.int16)


def summary(arr):
    ge=int((arr[1:]>=arr[0]-1e-8).sum())
    return [round(float(arr[0]),4),round(float(arr[1:].mean()),4),round(float(arr[1:].std()),4),
            ge,len(arr)-1,round((ge+1)/len(arr),6)]


def neighbours(mode,ctrl,bank,n=N):
    rng=np.random.default_rng(815761);scores={};examples=[];unit=[]
    for ring,data in bank.items():
        w=[r[1] for r in data];m=len(w)
        if ctrl=='ring':
            for j,r in enumerate(data):
                right=data[(j+1)%m]
                if not r[1] or not right[1]:continue
                examples.append([mode,ring,r[0],right[0],r[1],right[1],*related(r[1],right[1]),r[3],right[3]])
        for layout,dist,key,arr in distribution(w,ctrl,rng,n):
            for scope in scopes(ring):
                slot=(scope,layout,dist,key)
                if slot not in scores:scores[slot]=np.zeros(n+1,np.int16)
                if key=='series4':np.maximum(scores[slot],arr,out=scores[slot])
                else:scores[slot]+=arr
            if layout=='cycle' and dist==1:unit.append([mode,ctrl,ring,key,*summary(arr)])
    return [[mode,ctrl,*key,*summary(arr)] for key,arr in scores.items()],examples,unit


def ray_relation(mode,bank,n=N):
    # For each ring and cyclic offset compare to that ring's average of
    # matching rays on adjacent occupied slots, conditional on both measured.
    rng=np.random.default_rng(337913)
    scores=defaultdict(lambda:np.zeros((3,n+1)))
    for ring,obs in bank.items():
        m=len(obs);sh=np.r_[0,rng.integers(0,m,n)]
        links=np.array([related(a[1],b[1]) for a,b in zip(obs,obs[1:]+obs[:1])])
        for j,sample in enumerate(['review','auto','both'],2):
            v=np.array([r[j] for r in obs]);b=np.roll(v,-1)
            valid=(v>0)&(b>0);same=(v==b)&valid
            if not valid.any():continue
            base=same.sum()/valid.sum()
            sel=(np.arange(m)[:,None]+np.arange(m)[None,:])%m
            for k,feature in enumerate(F):
                keep=links[:,k].astype(bool)
                if not keep.any():continue
                yes=same[sel][:,keep].sum(axis=1)
                ok=valid[sel][:,keep].sum(axis=1)
                for scope in scopes(ring):
                    val=scores[sample,scope,feature]
                    val[0]+=ok[sh];val[1]+=yes[sh];val[2]+=(yes-base*ok)[sh]
    return [[mode,*key,int(a[0,0]),int(a[1,0]),round(a[1,0]-a[2,0],4),*summary(a[2])] for key,a in scores.items()]


def main():
    assert close('a','ba') and close('ab','a') and close('aba','aba') and not close('ab','ba')
    assert all(runs(np.array([[1,0,1,1],[1,1,1,1],[0,0,0,0],[1,0,0,1]],np.uint8),True)==[4,4,0,3])
    results=[];examples=[];each=[];rays=[]
    for mode in ('ZL','IT','strict'):
        bank=rings(mode)
        for ctrl in ('ring','length','start2'):
            tab,ex,unit=neighbours(mode,ctrl,bank)
            results.extend(tab);examples.extend(ex);each.extend(unit)
            print(mode,ctrl,[(r[5],r[6],r[7],r[-1]) for r in tab if r[2:5]==['outside','cycle',1]],flush=True)
        rays.extend(ray_relation(mode,bank))
    table('ring_neighbors.tsv','mode ring first second left right '+' '.join(F)+' rays1 rays2',examples)
    table('ring_series.tsv','mode control scope layout step feature observed average sd ge n tail',results)
    table('ring_each.tsv','mode control ring feature observed average sd ge n tail',each)
    table('ring_rays.tsv','mode source scope feature comparable equal expected excess avg sd ge n tail',rays)


if __name__=='__main__':main()
