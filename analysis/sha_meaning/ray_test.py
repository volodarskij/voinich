"""Apply the choice in RAY_CHOICE.md, keeping the scan out in every fold."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from collections import defaultdict, Counter
import csv
import numpy as np
from stars import BASE, N, groups, marks, matching, simulate, table
from ray_score import features, run, check
from rays import K,banned
import wedge


def predict():
    obs=marks()
    rows=[r for r in obs if r[7]]
    hold=banned()
    train=np.array([bool(r[9]) and r[0] not in hold for r in rows])
    test=np.array([bool(r[9]) and r[0] in hold for r in rows])
    assert len(rows)==252 and train.sum()==124 and test.sum()==35
    cols=features(rows,wedge.get)
    design=np.concatenate([cols[k] for k in ('prior','flex','wedge','path')],axis=2)
    prob=run(rows,design,train,1.)
    stats=[]
    for group,mask in [('calibration',train),('reserved',test)]:
        m=[r for r,t in zip(rows,mask) if t]
        data=check(m,prob[mask])
        print(group,*data,flush=True)
        counts=Counter(r[9] for r in m)
        stats.append([group,*data,*[counts[k] for k in K]])
    assert stats[0][2]==102
    table('ray_check.tsv','set n ok h5 h6 h7 h8 h9 h10 p5 p6 p7 p8 p9 p10 bits n5 n6 n7 n8 n9 n10',stats)
    byaddr={r[0]:p for r,p in zip(rows,prob)}
    records=[]; data={k:defaultdict(list) for k in ['all','agreed','agreed_wide','soft']}
    for r in obs:
        name,ring,pos,card,resource,x,y,ok,vote,hand,wide=r[:11]
        p=byaddr.get(name,np.zeros(6))
        v=int(K[p.argmax()]) if ok else 0
        agree=v if v==hand else 0
        either=v if v==wide else 0
        records.append([name,ring,pos,card,resource,x,y,ok,vote,hand,wide,int(name in hold),v,agree,either,
                        *[round(float(z),6) for z in p]])
        for key,a in zip(data,(v,agree,either,p)):
            assert len(data[key][ring])==pos-1
            data[key][ring].append(a)
    for k in data:
        for ring in data[k]:data[k][ring]=np.array(data[k][ring])
    table('ray_final.tsv','address ring position card scan x y assigned vote hand wide reserved automatic agree agree_wide score5 score6 score7 score8 score9 score10',records)
    return obs,data


def stats(a,pairs,sel,n):
    excess=np.zeros(n+1);usable=np.zeros(n+1,dtype=int);same=np.zeros(n+1,dtype=float)
    for u,i,v,j,t,l1,l2 in pairs:
        left=a[u];right=a[v]
        if left.ndim==1:
            valid=(left[:,None]>0)&(right[None,:]>0)
            agreement=(left[:,None]==right[None,:])&valid
        else:
            valid=(left.sum(axis=1)[:,None]>0)&(right.sum(axis=1)[None,:]>0)
            agreement=left@right.T
        if not valid.any():continue
        rate=agreement[valid].mean()
        pos=(sel[u][:,i],sel[v][:,j])
        score=agreement[pos];both=valid[pos]
        usable+=both;same+=score;excess+=score-both*rate
    ge=int((excess[1:]>=excess[0]-1e-8).sum())
    return [len(pairs),int(usable[0]),round(float(same[0]),4),round(float(same[0]-excess[0]),4),
            round(float(excess[0]),4),round(float(excess[1:].std()),4),ge,n,round((ge+1)/(n+1),6)]


def selectors(kind,a,n,seed):
    rng=np.random.default_rng(seed)
    look={}
    for k,s in sorted(a.items()):
        if kind=='rotation':
            offsets=np.r_[0,rng.integers(0,len(s),n)]
            sel=(offsets[:,None]+np.arange(len(s)))%len(s)
        else:
            sel=np.vstack([np.arange(len(s)),np.argsort(rng.random((n,len(s))),axis=1)])
        look[k]=sel.astype(np.uint8)
    return look


def main():
    obs,data=predict()
    loc={r[0]:(r[1],r[2]-1) for r in obs}
    out=[];matches=[]
    for kind in ('rotation','shuffle'):
        seed=721617
        sel=selectors(kind,data['all'],N,seed)
        for mode in ('strict','ZL','IT'):
            g=groups(mode)
            for include,exclude in [(0,0),(1,0),(0,1)]:
                pairs=matching(g,loc,include,exclude)
                if include and kind=='rotation':
                    for u,i,v,j,t,aa,bb in pairs:
                        matches.append([mode,t,aa,bb,*[data[key][k][w] for key in ('all','agreed') for k,w in [(u,i),(v,j)]]])
                for name in data:
                    s=stats(data[name],pairs,sel,N)
                    out.append([mode,include,exclude,name,kind,*s])
                    if mode=='strict' and not include and not exclude and kind=='rotation':
                        print(name,*s,flush=True)
                        if name=='all':
                            assert simulate(data[name],pairs,kind,seed,N)==s
    table('ray_pairs.tsv','mode label line1 line2 auto1 auto2 agree1 agree2',matches)
    table('ray_test.tsv','mode include_okeey skip_problem_rings feature control pairs comparable same expected excess sd ge n tail',out)


if __name__=='__main__':main()
