from image_test import *
from scipy.optimize import minimize
from scipy.special import softmax,logsumexp
from scipy.sparse import csr_matrix
Y=dict(zip(pages,labels('heads')))
def dataset(ed,join,vocab):
    rows=[];xx=[];idx={}
    for r in read(ed,join=join):
        if r.kind!='P0' or Y.get(r.p,-1)<0:continue
        n=len(r.words)
        for i,w in enumerate(r.words):
            if w not in vocab:continue
            d={'0':1,'1lang'+r.lang:1,'1hand'+r.hand:1,'1start':r.start,'1end':r.end,'1pos':i/max(1,n-1),'1n':n/10,'1line':min(1,r.line/20),'3heads':Y[r.p]-1,'4fake':int(w in ('dain','dal'))}
            for sign,j in [('L',i-1),('R',i+1)]:
                dist=i if sign=='L' else n-1-i
                d['1'+sign+str(min(dist,3))]=1
                if not 0<=j<n:continue
                cut=r.cuts[min(i,j)];u=r.words[j]
                d['1'+sign+cut]=1
                if cut!='.' or not u:continue
                for a,b in [('a',u[:1]),('b',u[-1:]),('c',u[:2]),('d',u[-2:])]:d['2'+sign+a+b]=1
            rows.append(dict(p=r.p,q=r.q,line=r.name,i=i+1,n=n,w=w,heads=Y[r.p],outside=int(r.p not in pages[:N])))
            xx.append(d)
            for k in d:idx.setdefault(k,len(idx))
    X=np.zeros((len(rows),len(idx)))
    for i,d in enumerate(xx):
        for k,v in d.items():X[i,idx[k]]=v
    return rows,X,list(idx)
def fit(A,y,B):
    shape=A.shape[1],y.shape[1]
    penalty=np.full(shape,2.);penalty[0]=.1
    def fun(w):
        w=w.reshape(shape);scores=A@w
        loss=logsumexp(scores,axis=1).sum()-(y*scores).sum()+.5*(penalty*w*w).sum()
        return loss,(A.T@(softmax(scores,axis=1)-y)+penalty*w).ravel()
    res=minimize(fun,np.zeros(np.prod(shape)),jac=True,method='L-BFGS-B')
    assert res.success
    return softmax(B@res.x.reshape(shape),axis=1)
def run(ed,join,extra):
    vocab=['dain','dal','s','dam']+(['daiin','dar','dair'] if extra else [])
    rows,X,cols=dataset(ed,join,vocab)
    y=np.eye(len(vocab))[[vocab.index(r['w']) for r in rows]]
    groups=np.array(['out' if r['outside'] else r['q'] for r in rows])
    print(ed,join,extra,len(rows),Counter(r['w'] for r in rows))
    for k,name in enumerate(['prior','layout','context','heads_model','fake']):
        A=csr_matrix(X[:,[i for i,c in enumerate(cols) if c[0] in ('0124' if k==4 else '0123'[:k+1])]])
        pred=np.zeros_like(y)
        for g in sorted(set(groups)):
            train=(groups!=g)&(groups!='out')
            pred[groups==g]=fit(A[train],y[train],A[groups==g])
        loss=-np.log2((y*pred).sum(1));correct=pred.argmax(1)==y.argmax(1)
        for i,r in enumerate(rows):
            r[name]=round(loss[i],6)
            if k in (2,3):r[name+'_guess']=vocab[pred[i].argmax()]
        for test in (False,True):
            ids=np.where((groups=='out')==test)[0];bins=defaultdict(list)
            for i in ids:bins[rows[i]['p']].append(i)
            print(name,'out' if test else 'in',len(bins),len(ids),round(np.mean([loss[v].mean() for v in bins.values()]),4),round(correct[ids].mean(),3))
    write(D/(ed+('_join' if join else '')+('_seven' if extra else '')+'_restore.tsv'),rows)
if __name__=='__main__':
    for e,j in [('ZL',False),('IT',False),('ZL',True)]:
        for extra in [False,True]:run(e,j,extra)
