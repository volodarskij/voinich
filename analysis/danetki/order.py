"""Determine the exact permutation of four rows using silhouette compatibility."""
from matched import *
from itertools import permutations
import hashlib

ORD=list(permutations(range(4)))
I=np.array(ORD)
DELTA=1.e-10
def solve(z,mask):
    v=np.array([[a[mask],b[mask]] for a,b in z],float)
    v-=v.mean(axis=2,keepdims=True)
    s=np.linalg.norm(v,axis=2,keepdims=True)
    v/=np.where(s<1e-10,1,s)
    M=-v[:,0]@v[:,1].T
    return M[I[:,:-1],I[:,1:]].sum(axis=1)
def rowinfo(r,typ,y):
    wins=(y.max()-y)<DELTA
    ranks=(y-y[0]>DELTA).sum()+1+(np.abs(y-y[0])<DELTA).sum()*.5-.5
    k=y.argmax()
    p=ORD[k]
    return dict(**r,mode=typ,decided=''.join('ABCD'[j]for j in p),
                correct=float(wins[0]/wins.sum()),top_count=int(wins.sum()),
                rank=ranks,forward=.5+.5*np.sign(round(y[0]-y[-1],10)),gap=y[0]-y[-1],
                score=y[0],best=y[k],bestgap=y[k]-np.partition(y,-2)[-2],
                best_reverse=float(wins[-1]/wins.sum()),
                **{'s'+str(j):float(x) for j,x in enumerate(y)})
def data_rows():
    tables=from_table()
    with np.load(B/'core_predictions.npz')as f:net=dict(f)
    for d in pages():
        p=d['folio'];hq=d['quire'];P=lineprofiles(d)
        if not P:continue
        T=typeprofiles(d,P,tables[hq][0]);lines,gs=index(d)
        Y={i:(z[:,0],z[:,1])for i,z in zip(P,net.get(p,[]))}
        for q in chunks(d):
            if not all(j in P for j in q):continue
            mask=np.logical_and.reduce([P[j][0]for j in q])
            if mask.sum()<60:continue
            base=dict(p=p,q=hq,sheet=d['bifolio'],start=d['lines'][q[0]][0],i=q[0])
            R=[P[j][1:3]for j in q]
            scores=solve(R,mask)
            # Shuffle the input IDs and verify that the score follows the data.
            order=ORD[int.from_bytes(hashlib.sha256(base['start'].encode()).digest()[:4],'big')%24]
            two=solve([R[j]for j in order],mask)
            assert all(abs(two[j]-scores[ORD.index(tuple(order[w] for w in t))])<1e-8 for j,t in enumerate(ORD))
            yield rowinfo(base,'R1',scores)
            yield rowinfo(base,'R4',solve([T[j][1:3]for j in q],mask))
            if p in net:yield rowinfo(base,'core',solve([Y[j]for j in q],mask))
            for shift in [-20,20]:
                keep=mask&np.roll(mask,-shift)
                keep[:20]=False;keep[-20:]=False
                if sum(keep)>=60:yield rowinfo(base,'shift'+str(shift*5),solve([(a,np.roll(b,-shift)) for a,b in R],keep))
            text=[simulate([''.join(v[1] for v in gs[u]) or '?' for u in lines[j]],tables[hq])for j in q]
            n=min(len(a)for a,b in text)
            if n>0:yield rowinfo(base,'no_x',solve([(a[:n],b[:n]) for a,b in text],np.ones(n,bool)))

def simulate_null(rows):
    by=defaultdict(lambda:np.zeros(24))
    for r in rows:
        a=np.array([r['s'+str(k)] for k in range(24)])
        flag=(a.max()-a)<DELTA;by[r['sheet']]+=flag/flag.sum()
    rng=np.random.default_rng(5357065)
    perm=sum(v[rng.integers(24,size=99999)]for v in by.values())
    real=sum(v[0]for v in by.values())
    return dict(n=len(rows),sheets=len(by),right=real,expected=len(rows)/24,
                mean=perm.mean(),p=(1+(perm>=real-DELTA).sum())/100000,
                forward=sum(r['forward']for r in rows),reverse=sum(r['best_reverse']for r in rows),
                rank=np.mean([r['rank']for r in rows]),top3=sum(r['rank']<=3 for r in rows),
                top6=sum(r['rank']<=6 for r in rows))
if __name__=='__main__':
    rows=list(data_rows())
    save(B/'order_rows.tsv',rows)
    summary=[]
    for mode in ['R1','R4','core','no_x','shift-100','shift100']:
        for block in ['all','other','M','T']:
            sub=[r for r in rows if r['mode']==mode and (block=='all' or block==r['q'] or (block=='other' and r['q'] not in 'MT'))]
            summary.append(dict(mode=mode,block=block,**simulate_null(sub)))
    save(B/'order.tsv',summary)
    print(summary[:4])
