"""Cross-fitted, matched choices in two transcriptions. Python >=3.10, numpy."""
import csv,sys,re
from pathlib import Path
from collections import defaultdict, Counter, namedtuple
import numpy as np
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'stage30'))
import iv
OUT=B/'out';OUT.mkdir(exist_ok=True)
def save(name,rows,cols=None):
    rows=list(rows)
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols or list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(rows)

def variant(w,op):
    if op=='P':m=re.search(r'[cs]h',w)
    elif op=='I':m=re.search(r'(?<!i)i{1,2}(?=n$)',w)
    elif op=='E':m=re.search('e+',w)
    elif op=='K':m=re.search('[kt]',w)
    else:raise ValueError(op)
    if not m or (op=='E' and len(m[0])>2):return None
    return (w[:m.start()]+'_'+w[m.end():],int(m[0] in ('sh','ii','ee','t')))
def readop(w,op):
    if len(op)==1:return variant(w,op)
    m=variant(w,op[0])
    if not m:return None
    v=variant(m[0].replace('_','!'),op[1])
    if not v:return None
    return v[0], (m[1],v[1],m[1]^v[1])[int(op[-1])]

Item=namedtuple('Item','q p row j key w val left right')
def collect(rows,op):
    groups=defaultdict(list);used=defaultdict(set)
    for r in rows:
        a=r.words
        for j,w in enumerate(a):
            k=readop(w,op)
            if not k:continue
            key,bit=k
            if len(op)==1:used[key,bit].add(r.q)
            if j==0 or j+1==len(a) or r.cuts[j-1:j+1]!=['.','.']:continue
            l,h=a[j-1],a[j+1]
            if not l or not h:continue
            vs=[readop(z,op) for z in [l,h]]
            if any(v and v[0]==key for v in vs):continue
            groups[r.q,r.p,key].append(Item(r.q,r.p,r.name,j+1,key,w,bit,l,h))
    return groups,used

def coverage(groups,used):
    ctr=Counter()
    for (q,p,key),items in groups.items():
        for it in items:
            own=bool(used[key,it.val]-{q});other=bool(used[key,1-it.val]-{q})
            ctr['n']+=1;ctr['seen']+=own;ctr['alternative']+=other;ctr['both']+=own and other
            if not other:ctr['absent']+=1
    return dict(ctr)
def pairs(groups):
    v=[];ends=[0];cells=[]
    for k,g in sorted(groups.items()):
        if len(set(r.val for r in g))!=2:continue
        v.extend(g);ends.append(len(v));cells.append(k)
    a=np.asarray(ends[:-1]);n=np.diff(ends)
    return v,a,n,cells
def simplify(w):
    return w.replace('ch','C').replace('sh','S')
def getX(v,side):
    ws=[simplify(x.left if side=='L' else x.right) for x in v]
    if side=='L':ws=[w[::-1] for w in ws]
    features=[]
    for w in ws:
        dd={'edge:'+w[0]:1.,'edge2:'+w[:2]:1.,'word:'+w:1.,'length':min(len(w),10)/4}
        for c in set(w):dd['has:'+c]=1.
        for c in ['ee','ii','qq','ai','eo','od']:
            if c in w:dd['has:'+c]=1.
        features.append(dd)
    names=Counter(k for d in features for k in d)
    cols={k:i for i,k in enumerate(sorted(k for k in names if names[k]>=12))}
    X=np.zeros((len(v),len(cols)))
    for i,dd in enumerate(features):
        for k,val in dd.items():
            if k in cols:X[i,cols[k]]=val
    return X

def prepare(v,a,n,seed,reps,checks=False):
    rng=np.random.default_rng(seed)
    y=np.array([r.val for r in v],dtype=np.int8)
    Y=np.zeros((len(v),reps+1+int(checks)),dtype=np.int8);Y[:,0]=y
    for start,sz in zip(a,n):
        sl=slice(start,start+sz)
        if reps:Y[sl,1:reps+1]=rng.permuted(np.broadcast_to(y[sl,None],(sz,reps)),axis=0)
        if checks:
            # Positive control. Preserve the number of each form, prefer left y.
            latent=np.array([2.5*int(r.left.endswith('y')) for r in v[sl]]) +rng.normal(size=sz)
            Y[start+latent.argsort()[-int(y[sl].sum()):],-1]=1
    # Pair weights. Sum of concordances can be computed without materialising all
    # n0*n1 pairs per permutation, via the weighted centered rank of the score.
    k=np.add.reduceat(y,a,dtype=int)
    wt=k*(n-k)/n
    return Y,wt

def runmodel(X,Y,v,a,n,cells,wt):
    X=X-np.repeat(np.add.reduceat(X,a,axis=0)/n[:,None],n,axis=0)
    # X is centred inside each exact form/page stratum. Its cross-product with
    # Y has already removed each stratum's mean. No held-out labels enter fit.
    groups=np.array([r.q for r in v]); books=sorted(set(groups))
    query=Y.astype(float)
    XtX=X.T@X+12*np.eye(X.shape[1])
    XtY=X.T@query
    pred=np.zeros_like(query)
    for q in books:
        loc=groups==q; Z=X[loc]
        # Fit on contributions from all other quires.
        coef=np.linalg.inv(XtX-Z.T@Z)@(XtY-Z.T@query[loc])
        pred[loc]=Z@coef
    pred=pred.round(9)
    # Direct evaluation of pair comparisons, ties count one half.
    result=np.zeros((len(cells),Y.shape[1]))
    for j,(s,m) in enumerate(zip(a,n)):
        for t in range(s+1,s+m):
            result[j]+=np.sum((Y[t]-Y[s:t])*np.sign(pred[t]-pred[s:t]),axis=0)/(2*m)
    total=.5+result.sum(0)/wt.sum()
    return total,pred[:,0],result[:,0]
def test(vn,rows,op,sides,reps,seed):
    g,u=collect(rows,op);basic=len(op)==1
    if basic:cover.append(dict(book=vn,op=op,**coverage(g,u)))
    v,a,n,cells=pairs(g)
    Y,wt=prepare(v,a,n,seed,reps,checks=basic)
    for side in sides:
        X=np.hstack([getX(v,s) for s in side])
        t,pred,dev=runmodel(X,Y,v,a,n,cells,wt)
        null=t[1:reps+1]
        z=dict(book=vn,op=op,side=side,n=len(v),cells=len(a),pages=len(set(r.p for r in v)),
          quires=len(set(r.q for r in v)),accuracy=round(t[0],6),
          p=round((1+(null>=t[0]-1e-10).sum())/(1+reps),6) if reps else '-',
          null95=round(np.quantile(null,.95),6) if reps else '-',
          injected=round(t[-1],6) if basic else '-')
        for q in ['T','M','MT']:
            sel=np.array([k[0] not in q for k in cells])
            z['excludeScore'+q]=round(.5+dev[sel].sum()/wt[sel].sum(),6) if sel.any() else '-'
        print(z,flush=True);scores.append(z)
        if basic:
            for r,sc in zip(v,pred):
                examples.append(dict(book=vn,op=op,side=side,**r._asdict(),score=sc))
            for q in sorted(set(k[0] for k in cells)):
                sel=np.array([k[0]==q for k in cells])
                byq.append(dict(book=vn,op=op,side=side,q=q,n=n[sel].sum(),weight=round(wt[sel].sum(),5),
                                accuracy=round(.5+dev[sel].sum()/wt[sel].sum(),6)))
def main():
    reps=int(sys.argv[1]) if len(sys.argv)>1 else 999
    for vn in ['ZL','IT']:
        rows=[r for r in iv.read(vn) if r.kind.startswith('P')]
        for i,op in enumerate('PIEK'):
            test(vn,rows,op,['L','R'],reps if vn=='ZL' else 0,6401+i)
        for i,op in enumerate(['PE','KE']):
            for bit in '012':test(vn,rows,op+bit,['LR'],0,6450+i)
    save('test.tsv',scores);save('coverage.tsv',cover);save('predictions.tsv',examples);save('quires.tsv',byq)
scores=[];cover=[];examples=[];byq=[]
if __name__=='__main__':main()
