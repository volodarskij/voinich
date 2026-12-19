"""Boundary contrasts for masked alternatives. Run with python3 -B run.py."""
from pathlib import Path
import csv
from collections import defaultdict
from functools import lru_cache
import sys
import os
for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0,str(BASE/'ai33'/'scribe'))
from prepare import hide, near, CHOICES
from iv import read
near = lru_cache(None)(near)
KEYS=['line','paragraph','page','section']
TAGS=['kt','prefix']
B=1999
R=128
SEED=681326
OUT=defaultdict(list)

def record(table,**kwargs):
    def fmt(x):
        return ('%.8f'%x if np.isfinite(x) else '-') if isinstance(x,(float,np.floating)) else x
    OUT[table].append({k:fmt(x) for k,x in kwargs.items()})

def save():
    for name,rows in OUT.items():
        with open(HERE/(name+'.tsv'),'w') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

def numbered(seq):
    codes={}
    return np.array([codes.setdefault(e,len(codes)) for e in seq],np.int32)

def getdata(ed,t):
    fields='q hand lang section pos line para page mask y first last pstart id panel'.split()
    buf=[]
    prev=None
    pos=para=page=0
    for ln,r in enumerate(r for r in read(ed) if r.kind=='P0'):
        newpage=not prev or prev.p!=r.p
        page+=newpage
        start=newpage or r.start or prev.end
        para+=start
        for i,w in enumerate(r.words):
            pos+=1
            z=hide(w,t)
            if z is not None:
                buf.append((r.q,r.hand,r.lang,r.ill,pos,ln,para,page,*z,i==0,
                            i==len(r.words)-1,start,r.name+'.w'+str(i+1),r.p))
        prev=r
    d={k:np.array(col) for k,col in zip(fields,zip(*buf))}
    d['block']=numbered(zip(d['q'],d['hand'],d['lang']))
    d['style']=numbered(zip(d['block'],d['section']))
    d['frame']=numbered(d['mask'])
    return d

def pairs(d):
    pos=d['pos']
    n=np.searchsorted(pos,pos+96,side='right')-np.arange(len(pos))-1
    a=np.repeat(np.arange(len(pos)),n)
    b=a+1+np.arange(len(a))-np.repeat(np.cumsum(n)-n,n)
    good=((d['block'][a]==d['block'][b]) & (d['page'][b]-d['page'][a]<=1)
            & (d['frame'][a]!=d['frame'][b]))
    a,b=a[good],b[good]
    m=d['mask'].tolist()
    far=np.array([not near(m[i],m[j]) for i,j in zip(a,b)])
    return a,b,far

def marginals(d,t,loose):
    role=d['first'].astype(int)
    if not loose:
        role+=2*(d['last'] & ~d['first'])+3*d['pstart']
    g=numbered(zip(d['style'],d['frame'],role))
    y=d['y']
    k=len(CHOICES[t])
    cnt=np.bincount(g*k+y,minlength=(g.max()+1)*k).reshape(-1,k)
    active=((cnt>0).sum(1)>1)[g]
    p=(cnt/cnt.sum(1,keepdims=True))[g]
    return g,p,active

def construct(d,pairs,active,keepnear):
    i,j,far=pairs
    ok=active[i]&active[j]&(keepnear|far)
    a,b=i[ok],j[ok]
    dist,ln,para,page=(d[f][b]-d[f][a] for f in ['pos','line','para','page'])
    section=d['style'][a]!=d['style'][b]
    # Exactly one of these five spatial relations holds.
    kind=(ln>0).astype(int)+(para>0)+(page>0)+section
    assert np.all((para>=page)&(ln>=para)&(dist>=ln))
    return a,b,dist,ln,para,page,kind

def match(d,v,z):
    a,b,dist,ln,para,page,kind=v
    good=(kind==z)|(kind==z+1)
    strata=d['style' if z<3 else 'block'][a]*100+dist
    if z==0:
        good&=(dist<=8)&(ln<=1)
    elif z==1:
        good&=(dist<=32)&(para<=1)
        strata=strata*100+ln
    elif z==2:
        good&=(para<=3)
        strata=(strata*100+ln)*4+para
    idx=np.flatnonzero(good)
    levels,cells=np.unique(strata[idx],return_inverse=True)
    counts=np.bincount(2*cells+kind[idx]-z,minlength=2*len(levels)).reshape(-1,2)
    n,m=counts[cells].T
    # Each within-boundary pair carries m/(n+m). Each crossing carries -n/(n+m).
    w=np.where(kind[idx]==z,m,-n)/(n+m)
    both=w!=0
    idx,w=idx[both],w[both]
    return idx,w

def signprob(x):
    if len(x)==0: return np.nan
    sums=np.zeros(1)
    for v in x:
        sums=np.concatenate((sums+v,sums-v))
    return (np.abs(sums)>=abs(sum(x))-1e-12).mean()

def score(y,p,a,b):
    resid=np.eye(p.shape[1])[y]-p
    return np.einsum('ij,ij->i',resid[a],resid[b])

def avg(x,w):
    return np.dot(x,w)/w.sum() if len(x) else np.nan

def summary(info,d,v,stat,z,idx,w,detail):
    a,b=v[:2]
    kk=KEYS[z]
    quires=d['q'][a[idx]]
    hit=(d['y'][a[idx]]==d['y'][b[idx]]).astype(float)
    vals=stat[idx]
    diffs=[]
    levels=[]
    for q in np.unique(quires):
        choose=quires==q
        diffs.append(vals[choose]@w[choose])
        levels.append([vals[choose & (w>0)] @ w[choose & (w>0)],
                       vals[choose & (w<0)] @ -w[choose & (w<0)]])
        if detail:
            record('quires',**info,boundary=kk,q=q,
                   within=sum(w[choose]>0),across=sum(w[choose]<0),
                   weight=w[choose & (w>0)].sum(),numerator=diffs[-1],
                   delta=diffs[-1]/w[choose & (w>0)].sum())
    if detail:
        for side,lev in zip(('in','out'),zip(*levels)):
            record('levels',**info,boundary=kk,side=side,n_q=len(lev),
                   pos_q=sum(l>0 for l in lev),p_sign=signprob(lev))
    inside=w>0
    across=w<0
    n=w[inside].sum()
    def both(x):
        return tuple(avg(x[t],abs(w[t])) for t in (inside,across))
    x,y=both(vals)
    r,s=both(hit)
    crossidx=idx[across]
    out=dict(**info,boundary=kk,n_q=len(diffs),pos_q=sum(u>0 for u in diffs),
             n_within=inside.sum(),n_across=across.sum(),n_tokens=len(np.unique(np.r_[a[idx],b[idx]])),
             n_edges=len(np.unique(d[['line','para','page','page'][z]][b[crossidx]])),
             weight=n,raw_in=r,raw_out=s,in_adj=x,out_adj=y,delta=x-y,p_sign=signprob(diffs))
    if detail:
        # Print the first positive and negative examples on either side for audit.
        for side in ('in','out'):
            for sgn in (1,-1):
                edges=np.flatnonzero(((w>0)==(side=='in')) & (sgn*vals>0))
                if len(edges):
                    h=edges[0]
                    j=idx[h]
                    l,r=a[j],b[j]
                    record('examples',**info,boundary=kk,side=side,distance=v[2][j],
                           id1=d['id'][l],id2=d['id'][r],mask1=d['mask'][l],mask2=d['mask'][r],
                           label1=CHOICES[int(info['task']=='prefix')][d['y'][l]] or '∅',
                           label2=CHOICES[int(info['task']=='prefix')][d['y'][r]] or '∅',
                           score=vals[h],weight=abs(w[h]))
        if z==3:
            for panel in np.unique(d['panel'][b[crossidx]]):
                cut=crossidx[d['panel'][b[crossidx]]==panel]
                l,r=a[cut[0]],b[cut[0]]
                record('sections',**info,q=d['q'][l],left=d['panel'][l],right=panel,
                       old=d['section'][l],new=d['section'][r],hand=d['hand'][l],
                       lang=d['lang'][l],n=len(cut))
    return out

def permute(d,g,p,v,matches,results,info,rng):
    # Restrict to pairs contributing to at least one contrast. Keep full pools.
    keep=np.unique(np.concatenate([m[0] for m in matches]))
    a,b=v[0][keep],v[1][keep]
    weights=np.zeros((len(keep),8))
    for z,(idx,w) in enumerate(matches):
        wt=abs(w)
        weights[np.searchsorted(keep,idx),2*z+(w<0).astype(int)]=wt
    weights/=np.maximum(weights.sum(0),1e-12)
    y=d['y']
    order=np.argsort(g,kind='stable')
    groups=np.split(order,np.flatnonzero(np.diff(g[order]))+1)
    active=[e for e in groups if np.any(y[e]!=y[e[0]])]
    slots=np.concatenate(active)
    # Shuffle all strata via one stable sort by (stratum, iid uniform).
    sortedlabels=y[np.lexsort((y,g))][np.isin(g[order],g[slots])]
    gslot=g[slots]
    def draw(latent=None, qweight=None, noise_factor=0.25):
        yy=y.copy()
        noise=rng.standard_normal(len(slots))
        priority=noise if latent is None else latent+noise_factor*noise
        yy[slots[np.lexsort((priority,gslot))]]=sortedlabels
        val=score(yy,p,a,b)
        if qweight is not None:
            groups,w=qweight
            return np.bincount(groups,weights=w*val)[1:]
        return val@weights
    def tail(null,x):
        return (1+(abs(null)>=abs(x)-1e-12).sum(axis=0))/(len(null)+1)
    perm=np.array([draw() for _ in range(B)])
    for z,res in enumerate(results):
        if not res['n_q']:continue
        nul=perm[:,2*z]-perm[:,2*z+1]
        res.update(p_perm=tail(nul,res['delta']),p_in=tail(perm[:,2*z],res['in_adj']),
                   p_out=tail(perm[:,2*z+1],res['out_adj']))
        if z==3: continue
        diffwt=weights[:,2*z]-weights[:,2*z+1]
        groups=np.zeros(len(keep),dtype=int)
        rows=diffwt!=0
        groups[rows]=numbered(d['q'][a[rows]])+1
        aux=np.random.default_rng(9913+100*z+10*int(info['edition']=='IT')+int(info['task']=='kt'))
        for test in ('shuffle',KEYS[z],'weak'):
            block=d[['line','para','page'][z]][slots]
            if test=='weak':
                old,rng=rng,aux
            draws=np.array([draw(None if test=='shuffle' else rng.standard_normal(block.max()+1)[block],
                                 (groups,diffwt),4.0 if test=='weak' else 0.25) for _ in range(R)])
            if test=='weak':
                rng=old
            dif=draws.sum(1)
            qs=np.array([signprob(row) for row in draws])
            pp=tail(nul[:,None],dif)
            record('calibration',**info,boundary=KEYS[z],test=test,n=R,mean_delta=dif.mean(),
                   rejected=(pp<=0.05/6).sum(),positive_rejected=((pp<=0.05/6)&(dif>0)).sum(),
                   both_positive=((pp<=0.05/6)&(dif>0)&(qs<=0.05/6)).sum())

def distance_check(info,d,v,stat):
    a,b,dist,ln=v[:4]
    rows=np.flatnonzero((ln==0)&((dist==1)|((dist>=5)&(dist<=8))))
    line=d['line'][a[rows]]
    near=dist[rows]==1
    n=np.bincount(line[near],minlength=line.max()+1)[line]
    m=np.bincount(line[~near],minlength=line.max()+1)[line]
    w=np.where(near,m,-n)/(n+m)
    for mode in ('all','noMT'):
        ok=(w!=0)
        q=d['q'][a[rows]]
        if mode=='noMT': ok&=~np.isin(q,['M','T'])
        values=stat[rows]*w
        us=np.unique(q[ok])
        diffs=[values[ok&(q==u)].sum() for u in us]
        k=w[ok&near].sum()
        record('distance',**info,mode=mode,n_q=len(us),pos_q=sum(v>0 for v in diffs),
               n_lines=len(np.unique(line[ok])),n_close=sum(ok&near),n_far=sum(ok&~near),
               close=values[ok&near].sum()/k,far=-values[ok&~near].sum()/k,
               delta=sum(diffs)/k,p_sign=signprob(diffs))

def main():
    for ed in ['ZL','IT']:
        for t in range(2):
            d=getdata(ed,t)
            pool=pairs(d)
            info=dict(edition=ed,task=TAGS[t])
            print(info,flush=True)
            for mode in ['primary','loose','near']:
                g,p,active=marginals(d,t,mode=='loose')
                v=construct(d,pool,active,mode=='near')
                a,b,dist,ln,para,page,kind=v
                stat=score(d['y'],p,a,b)
                if mode=='primary':
                    distance_check(info,d,v,stat)
                    record('coverage',**info,positions=len(active),exchangeable=active.sum(),
                           exchangeable_groups=len(np.unique(g[active])),pairs=len(a))
                    for z,area in enumerate(['same_line','same_paragraph','same_page','same_section','new_section']):
                        prev=0
                        for top in (1,2,4,8,16,32,64,96):
                            take=(kind==z)&(dist>prev)&(dist<=top)
                            if take.any():
                                record('profile',**info,relation=area,minimum=prev+1,maximum=top,
                                       n=take.sum(),n_q=len(np.unique(d['q'][a[take]])),
                                       raw=(d['y'][a[take]]==d['y'][b[take]]).mean(),adj=stat[take].mean())
                            prev=top
                matches=[match(d,v,z) for z in range(4)]
                results=[]
                for z,(idx,w) in enumerate(matches):
                    row=summary(info,d,v,stat,z,idx,w,mode=='primary')
                    if mode=='primary':
                        results.append(dict(**row,p_perm=np.nan,p_in=np.nan,p_out=np.nan))
                        sel=~np.isin(d['q'][a[idx]],['M','T'])
                        noMT=summary(info,d,v,stat,z,idx[sel],w[sel],False)
                        record('sensitivity',mode='noMT',**noMT)
                    else:record('sensitivity',mode=mode,**row)
                if mode=='primary':
                    rng=np.random.default_rng(SEED+t+2*int(ed=='IT'))
                    permute(d,g,p,v,matches,results,info,rng)
                    for row in results:record('contrasts',**row)
            save()

if __name__=='__main__':main()
