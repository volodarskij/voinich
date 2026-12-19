"""Re-link anonymous samples of a repeated word from disjoint sets of folios.
Execute with python3 -B roles.py. No writes outside this directory.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import csv, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sha_meaning'))
from loci import paragraphs
K=8
N=32
B=9999
SETS=['L','LR','LRP','LRPS','R','P','S','PS','UV','LRUV','F']
def read(p):
    with open(HERE/p, encoding='utf-8') as f: return list(csv.DictReader(f,delimiter='\t'))
def save(p,rows):
    rows=list(rows)
    with open(HERE/p,'w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(float(v),7) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
META={r['page']:r for r in read('../sha_meaning/page_meta.tsv')}
def tokens(mode='ZL'):
    for p,l,typ,ws,gaps in paragraphs(mode):
        r=META[p]
        n=len(ws)
        for i,w in enumerate(ws):
            if not w: continue
            left=ws[i-1] if i and gaps[i]=='.' else ''
            right=ws[i+1] if i<n-1 and gaps[i+1]=='.' else ''
            role='solo' if n==1 else 'first' if not i else 'last' if i==n-1 else 'mid'
            yield (r['quire'],r['bifolio'],p,l,i+1,w,left,right,role,r['section'])

def corpus(mode,split):
    sides=[defaultdict(list),defaultdict(list)]
    for q,b,p,l,i,w,u,v,r,s in tokens(mode):
        if split=='small' and q in 'MT':continue
        side=int(q not in 'ACEGIKMOQSU') if split=='quire' else 1-int(b[1:])%2
        sides[side][w].append((u,v,r,s,l+':'+str(i)))
    def mid(seq):return [z for z in seq if z[0] and z[1]]
    words=sorted(w for w,x in sides[0].items() if len(mid(x))>=K and len(mid(sides[1].get(w,[])))>=K)
    print(mode,split,len(words),flush=True)
    vocab={j:{} for j in 'LRPSUV'}
    def obs(table):
        x=[]
        for w in words:
            a=table[w]; m=mid(a)
            def enc(k,y):
                d=vocab[k]
                return np.array([d.setdefault(e,len(d)) for e in y],int)
            x.append((dict(L=enc('L',[u[-1] for u,v,*_ in m]),R=enc('R',[v[0] for u,v,*_ in m]),
                           U=enc('U',[u[0] for u,v,*_ in m]),V=enc('V',[v[-1] for u,v,*_ in m]),
                           P=enc('P',[r for u,v,r,s,_ in a]),S=enc('S',[s for u,v,r,s,_ in a])),
                      a,m))
        return x
    return words,list(map(obs,sides)),vocab

def draw(X,vocab,rng):
    vals={j:np.zeros((len(X),len(v))) for j,v in vocab.items()}
    picks=[]
    for i,(d,a,m) in enumerate(X):
        ia=rng.choice(len(a),K,False)
        im=rng.choice(len(m),K,False)
        for k,r in vals.items():
            r[i,:]=np.bincount(d[k][ia if k in 'PS' else im],minlength=r.shape[1])
        picks.append((' '.join(a[j][-1] for j in ia),' '.join(m[j][-1] for j in im)))
    return {k:np.sqrt(v/K) for k,v in vals.items()},picks

def ranks(S):
    # Bigger similarity first. Use min rank for threshold, mid-rank for reporting.
    order=np.sort(S,axis=1)
    n=len(S)
    low=np.stack([np.searchsorted(a,b,side='left') for a,b in zip(order,S)])
    high=np.stack([np.searchsorted(a,b,side='right') for a,b in zip(order,S)])
    return (n-high+1,n-(low+high-1)*.5)
def permutations(words,rng):
    n=len(words)
    same=defaultdict(list)
    for i,w in enumerate(words): same[(w[0],w[-1])].append(i)
    ix=np.broadcast_to(np.arange(n),(B,n))
    perm=rng.permuted(ix,axis=1)
    cond=ix.copy()
    for c in same.values():
        if len(c)>1:cond[:,c]=rng.permuted(ix[:,c],axis=1)
    return perm,cond,[len(same[(w[0],w[-1])]) for w in words]

def summary(M,idx):
    vec=M[np.arange(len(M)),idx].mean(axis=1)
    return vec.mean(),(1+(vec>=M.diagonal().mean()-1e-10).sum())/(1+len(idx))

def run(mode,split):
    words,X,vocab=corpus(mode,split)
    seed=27491
    rng=np.random.default_rng(seed)
    n=len(words)
    matrices={k:np.zeros((n,n)) for k in SETS}
    rk={k:np.zeros((n,n)) for k in SETS}
    sizes=defaultdict(list);hits=defaultdict(list)
    # Frequency alone is an unsampled alternative, compare proportional frequencies.
    freq=[np.log(np.array([len(a) for d,a,m in x])/sum(len(a) for d,a,m in x)) for x in X]
    F=-abs(freq[0][:,None]-freq[1][None,:])
    for trial in range(N):
        (a,ap),(b,bp)=[draw(x,vocab,rng) for x in X]
        sims={k:np.round(a[k]@b[k].T,10) for k in a}
        sims['F']=F
        for direction in (0,1):
            ranks1={k:ranks(m.T if direction else m) for k,m in sims.items()}
            for group in SETS:
                keep=np.logical_and.reduce([ranks1[k][0]<=(n+1)//2 for k in group])
                avgrank=sum(ranks1[k][1] for k in group)/len(group)
                rr=ranks(-avgrank)[1] if len(group)>1 else avgrank
                rk[group]+=rr.T if direction else rr
                matrices[group]+=keep.T if direction else keep
                sizes[group].append(keep.sum(axis=1))
                hits[group].append(keep.diagonal())
                if trial==direction==0 and split=='bifolio' and mode=='ZL' and group=='LRPS':
                    save('draw.tsv',[dict(word=w,A_any=ap[j][0],A_neighbours=ap[j][1],
                        B_any=bp[j][0],B_neighbours=bp[j][1],**{axis:' '.join(np.array(words)[ranks1[axis][0][j]<=(n+1)//2]) for axis in group},
                        intersection=' '.join(np.array(words)[keep[j]]),correct=int(keep[j,j]),rank=rr[j,j]) for j,w in enumerate(words)])
    perm,cond,nb=permutations(words,rng)
    rows=[]
    for group in SETS:
        M=matrices[group]/(2*N)
        r=rk[group]/(2*N)
        assert np.isclose(M.diagonal().mean(),np.mean(hits[group]))
        assert np.isclose(n*M.mean(),np.mean(sizes[group]))
        _,p=summary(M,perm)
        mean_edge,pe=summary(M,cond)
        rows.append(dict(mode=mode,split=split,axes=group,n=n,words_with_edge_peers=sum(v>1 for v in nb),size=n*M.mean(),hit=M.diagonal().mean(),chance=M.mean(),
                         excess=M.diagonal().mean()-M.mean(),p=p,edge_null=mean_edge,edge_diff=M.diagonal().mean()-mean_edge,p_edge=pe,
                         mean_rank=np.mean(r.diagonal()),chance_rank=(n+1)*.5))
    order=np.argsort(rk['LRPS'],axis=1)
    detail=[]
    for i,w in enumerate(words):
        d=dict(mode=mode,split=split,word=w,A=len(X[0][i][1]),B=len(X[1][i][1]),n=n,peers=nb[i]-1)
        for g in SETS[:4]:
            d[g+'_size']=np.mean(sizes[g],axis=0)[i];d[g+'_hit']=np.mean(hits[g],axis=0)[i]
        d['rank']=rk['LRPS'][i,i]/(2*N)
        d['closest_others']=' '.join(words[j] for j in order[i] if j!=i).split(' ',5)[:5]
        d['closest_others']=' '.join(d['closest_others'])
        detail.append(d)
    return rows,detail
if __name__=='__main__':
    a=[];b=[]
    for mode,s in [('ZL','bifolio'),('ZL','quire'),('ZL','small'),('IT','bifolio'),('ZL+','bifolio')]:
        summary1,detail=run(mode,s)
        a+=summary1;b+=detail
    save('roles.tsv',a);save('identity.tsv',b)
