from pathlib import Path
import numpy as np,csv
from collections import Counter
D=Path(__file__).resolve().parent
def read(file):
    with (D.parent/file).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(file,cols,rows):
    with (D/file).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(cols.split());out.writerows(rows)
def fold(q):return (ord(q)-65)%4
def loss(y,z):return (np.logaddexp(0,z)-y*z)/np.log(2)
stats=[];parts=[]
def compare(book,task,label,qs,y,z,ref):
    l=loss(y,z);d=loss(y,ref)-l
    a=np.array([[d[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
    b=a[np.random.default_rng(67).integers(len(a),size=(6000,len(a)))].sum(1)
    acc=lambda p:np.mean((1+np.sign(p)*(2*y-1))/2)
    stats.append([book,task,label,len(y),*np.round([l.mean(),d.mean(),*np.quantile(b[:,0]/b[:,1],[.025,.975]),acc(z),acc(ref)],6)])
    for i in range(4):
        t=np.array([fold(q)==i for q in qs])
        parts.append([book,task,label,i,sum(t),round(d[t].mean(),6)])

def features(rows):
    past={}
    for r in rows:
        k=r['kind'];x=r['left'];w=r['base'];l=r['lang'];a=x[-1];s=r['segment']
        h=past.get(s,[])
        prev=tuple(h[-1:]);last3=tuple(h[-3:])
        base=[k,l,(k,l),(k,a),(k,l,a),(k,x[-2:]),(k,x),(k,r['word']=='2'),
              w,(l,w),w[:2],w[:3],(k,w[-2:]),(k,len(w)),(k,len(x))]
        for i in range(1,4):base.append((k,i,tuple(h[-i:-i+1] if i>1 else h[-1:])))
        cross=[(a,w[:2]),(a,w[:3]),(a,w),(k,a,w[-2:]),(k,a,len(w)),(x[-2:],w[:2]),(x,w)]
        hist=[(k,last3),(k,a,prev),(k,l,prev),(w[:2],prev),(k,a,last3)]
        yield base,cross,hist
        past[s]=h[-2:]+[(k,r['bit'])]
def logistic(features,cols,qs,y):
    ids={};idx=np.array([[ids.setdefault((j,i,x),len(ids)) for j in cols for i,x in enumerate(f[j])] for f in features])
    flat=idx.ravel();n=idx.shape[1];out=np.zeros(len(y))
    for f in range(4):
        test=np.array([fold(q)==f for q in qs]);tr=~test
        scale=4+.25*np.bincount(flat,np.repeat(tr,n))
        w=v=np.zeros(len(ids))
        for it in range(100):
            err=(1/(1+np.exp(-v[idx].sum(1)))-y)*tr
            g=np.bincount(flat,np.repeat(err,n))+4*v
            new=v-g/(scale*n)
            v=new+it/(it+3)*(new-w);w=new
        out[test]=w[idx[test]].sum(1)
    return out
def modifiers(book):
    rows=read('modifiers/'+book+'.tsv')
    X=list(features(rows));qs=np.array([r['quire'] for r in rows])
    y=np.array([int(r['bit']) for r in rows])
    ref=logistic(X,[0],qs,y)
    for label,cols in [('cross',[0,1]),('history',[0,2]),('both',[0,1,2])]:
        z=logistic(X,cols,qs,y)
        for k in ['QD','Q','D']:
            t=np.array([r['kind'] in k for r in rows])
            compare(book,k,label,qs[t],y[t],z[t],ref[t])

    # Remove just the interaction of language and last sign.
    reduced=[(f[0][:3]+f[0][4:],) for f in X]
    no=logistic(reduced,[0],qs,y)
    for k in ['QD','Q','D']:
        t=np.array([r['kind'] in k for r in rows])
        compare(book,k,'langByLast',qs[t],y[t],ref[t],no[t])

def kernel(x):
    a=(x*x).sum(1)
    return np.exp(-np.maximum(0,a[:,None]+a[None,:]-2*x@x.T)/x.shape[1])
def halves(book):
    words={r['page']+'.'+r['line']:r['words'].split() for r in read('grid16/'+book+'.tsv')}
    pairs=[r for r in read('walsh/pairs.tsv') if r['book']==book and r['task']=='line']
    qs=np.array([r['quire'] for r in pairs]);n=len(qs)
    def split(w):
        return [[h.count(c) for c in 'oeaydiklrtnqshcpfmg'] for h in (''.join(w[:len(w)//2]),''.join(w[len(w)//2:]))]
    x=np.array([[split(words[r[j]]) for j in ['first','second']] for r in pairs],float)
    L=x.sum(-1,keepdims=True)
    y=np.ones(n);pred=np.zeros((4,n))
    def core(w):
        i=len(w)//2
        return [[h.count(c) for c in 'oeaydiklrtnqshcpfmg'] for h in (''.join(w[:i-1]),''.join(w[i+1:]))]
    mid=np.array([[core(words[r[j]]) for j in ['first','second']] for r in pairs],float)
    mid/=mid.sum(-1,keepdims=True)
    pred=np.zeros((8,n))
    for f in range(4):
        test=np.array([fold(q)==f for q in qs]);tr=~test
        def pair_kernel(data,rbf):
            # Kernel of the difference between the two possible assemblies.
            mats=[]
            for j in range(2):
                z=data[:,:,j,:]
                z=(z-z[tr].mean((0,1)))/np.maximum(z[tr].std((0,1)),1e-6)
                if rbf:
                    K=kernel(np.vstack((z[:,0],z[:,1])))
                    mats.append(K[:n,:n]+K[n:,n:]-K[:n,n:]-K[n:,:n])
                else:
                    v=z[:,0]-z[:,1];mats.append(v@v.T/v.shape[1])
            k=mats[0]*mats[1]
            return k/k.diagonal()[tr].mean()
        linear=pair_kernel(L,False); curved=pair_kernel(L,True)
        comp=pair_kernel(x/L,True)
        best=linear+pair_kernel(x/L,False)
        trimmed=linear+pair_kernel(mid,False)
        for j,K in enumerate([linear,linear+curved,linear+curved+comp,linear+curved+pair_kernel(x/L,False),best,best+comp,trimmed,trimmed+pair_kernel(mid,True)]):
            # Kernel ridge with fixed penalty. Clip away from certainty.
            c=np.linalg.solve(K[tr][:,tr]+32*np.eye(sum(tr)),y[tr])
            v=np.clip(K[test][:,tr]@c,-.95,.95)
            pred[j,test]=np.log((1+v)/(1-v))
    for j,label in enumerate(['lengthRBF','compositionRBF','compositionLinear'],1):
        compare(book,'halves',label,qs,y,pred[j],pred[0 if j==1 else 1])
    for j,base,label in [(4,0,'linearVsLength'),(5,4,'nonlinearExtra'),(6,0,'trimmedLinear'),(7,6,'trimmedExtra')]:
        compare(book,'halves',label,qs,y,pred[j],pred[base])
for b in ('ZL','IT'):
    halves(b);modifiers(b)
save('scores.tsv','book task model n bits gain low high accuracy baseAccuracy',stats)
save('folds.tsv','book task model fold n gain',parts)
