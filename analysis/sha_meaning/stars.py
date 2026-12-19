"""Rotate figure-to-label alignments independently within the whole rings."""
from itertools import combinations
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import csv, math, sys
import numpy as np
from loci import BASE, corpus, table, MODES
from sky import RDIR

N=49999
EDGE={'f72r2.12','f72r1.16'}
ISSUES={'f72v2.2','f72v3.2'}


def groups(mode):
    book=corpus('IT' if mode=='IT' else 'ZL')
    out=defaultdict(list)
    for k,(kind,ws) in book.items():
        if kind!='Lz' or not all(ws):continue
        if mode=='strict' and not all(corpus(m).get(k)==[kind,ws] for m in MODES):continue
        out[' '.join(ws)].append(k)
    return out


def marks():
    points=list(csv.DictReader((BASE/'stars_points.tsv').open(),delimiter='\t'))
    words=(BASE/'stars_readings.txt').read_text().split()
    meta=list(csv.DictReader((BASE/'stars_cards.tsv').open(),delimiter='\t'))
    out=[];rings=defaultdict(list)
    for r,p,token in zip(meta,points,words,strict=True):
        assert r['card']==p['card'] and r['scan']==p['scan']
        ok=int(p['assigned'])
        if token=='-':f='u';a=0
        else:f=token[1];a=int(token[0])
        strict=a if ok and '?' not in token else 0
        figure=p['figure']
        color=0 if not ok or f=='u' else 'ogf'.index(f)+1
        barrel=0 if not ok or figure in ('-','u') else 1+int(figure in 'ba')
        clothes=0 if not ok or figure in ('-','u') else 1+int(figure in 'da')
        out.append([r['address'],r['ring'],int(r['position']),int(r['card']),r['scan'],int(p['x']),int(p['y']),ok,
                    token,strict,a if ok else 0,color,barrel,clothes])
    out.sort(key=lambda t:(t[1],t[2]))
    table('stars_scores.tsv','address ring position card scan x y assigned vote rays with_uncertain color vessel clothing',out)
    return out


def matching(g,ids,include,exclude):
    pairs=[]
    for t,places in g.items():
        for a,b in combinations(places,2):
            if a not in ids or b not in ids:continue
            u,i=ids[a];v,j=ids[b]
            if u==v or not include and {a,b}==EDGE or exclude and (u in ISSUES or v in ISSUES):continue
            pairs.append((u,i,v,j,t,a,b))
    return pairs


def simulate(a,pairs,kind,seed,n=N):
    if not pairs:return [0,0,0,0,0,0,0,0,1.0]
    rng=np.random.default_rng(seed)
    selectors={}
    for k,s in sorted(a.items()):
        if kind=='rotation':
            offsets=np.r_[0,rng.integers(0,len(s),n)]
            selectors[k]=(offsets[:,None]+np.arange(len(s)))%len(s)
        else:
            selectors[k]=np.vstack([np.arange(len(s)),np.argsort(rng.random((n,len(s))),axis=1)])
    excess=np.zeros(n+1);usable=np.zeros(n+1,dtype=int);same=np.zeros(n+1,dtype=int)
    for u,i,v,j,t,l1,l2 in pairs:
        left=a[u];right=a[v];x=left[left>0];y=right[right>0]
        if not len(x) or not len(y):continue
        rate=(x[:,None]==y).mean()
        z=left[selectors[u][:,i]]
        w=right[selectors[v][:,j]]
        yes=(w>0)&(z>0)
        usable+=yes
        same+=yes&(z==w)
        excess+=yes*((z==w)-rate)
    ge=int((excess[1:]>=excess[0]-1e-8).sum())
    return [len(pairs),int(usable[0]),int(same[0]),round(float(same[0]-excess[0]),4),
            round(float(excess[0]),4),round(float(excess[1:].std()),4),ge,n,round((ge+1)/(n+1),6)]


def verify_null():
    a={r:np.arange(1,13) for r in 'ABCD'}
    pairs=[('A',i,b,i,'','','') for i in range(12) for b in 'BCD']
    for k in ('rotation','shuffle'):
        n=simulate(a,pairs,k,230,9999)
        assert n[1]==n[2]==36 and n[-1]<.005
        no=simulate({r:np.ones(12) for r in a},pairs,k,230,999)
        assert no[-1]==1 and no[4]==0


def main():
    verify_null()
    obs=marks()
    ids={r[0]:(r[1],r[2]-1) for r in obs}
    kinds=['rays','with_uncertain','color','vessel','clothing']
    data={name:defaultdict(list) for name in kinds}
    for r in obs:
        for i,k in enumerate(kinds,9):
            assert len(data[k][r[1]])==r[2]-1
            data[k][r[1]].append(r[i])
    for name in kinds:
        for k in data[name]:data[name][k]=np.array(data[name][k],dtype=np.int16)
    out=[];places=[];witness=[]
    for mode in ('strict','ZL','IT'):
        g=groups(mode)
        for t,ps in g.items():
            if len(ps)>1:
                witness.append([mode,t,len(t.replace(' ','')),sha256(t.encode()).hexdigest(),len(ps),','.join(ps)])
        for include,exclude in [(0,0),(1,0),(0,1)]:
            ps=matching(g,ids,include,exclude)
            if include:
                for u,i,v,j,t,a,b in ps:
                    places.append([mode,t,a,b,u,v,*[int(data[k][ring][p]) for k in kinds for ring,p in [(u,i),(v,j)]]])
            for name in kinds:
                for kind in ('rotation','shuffle'):
                    stats=simulate(data[name],ps,kind,721617,N)
                    out.append([mode,include,exclude,name,kind,*stats])
        print(mode,len(g),sum(map(len,g.values())),len(matching(g,ids,False,False)),flush=True)
    table('stars_pairs.tsv','mode label line1 line2 ring1 ring2 '+' '.join(k+str(j) for k in kinds for j in [1,2]),places)
    table('stars_repeats.tsv','mode label length sha256 n lines',witness)
    table('stars_test.tsv','mode include_okeey skip_problem_rings feature control pairs comparable same expected excess sd ge n tail',out)


if __name__=='__main__':main()
