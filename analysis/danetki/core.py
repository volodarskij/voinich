"""Predict upper and lower extensions on held-out quires from narrow bands of script."""
from optical import *
from scipy.linalg.blas import sgemm
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import tempfile,sys

def feature(p):
    d=data(p);P=lineprofiles(d)
    if not P:return
    with Image.open(SCANS/(p+'.jpg')) as im:
        a=np.asarray(im.convert('RGB'))[:,:,1].copy()
    X=np.arange(0,d['width'],5)
    patch=[];ys=[];where=[];types=[]
    for i,rec in P.items():
        h=rec[5];line=d['lines'][i]
        xx=np.clip(np.rint(X[:,None]+h*np.linspace(-2.4,2.4,25)).astype('int32'),0,d['width']-1)
        yy=np.clip(np.rint(baseln(line,xx)[:,None,:]+h*np.linspace(-.95,-.05,6)[None,:,None]).astype('int32'),0,d['height']-1)
        vals=a[yy,xx[:,None,:]].reshape(len(X),150).astype('float32')
        white=np.partition(vals,142,axis=1)[:,142:143]
        patch.append(np.rint(np.clip(1-vals/np.maximum(white,65),0,.8)*300).astype('uint8'))
        ys.append(np.column_stack([rec[0],rec[1],rec[2]]).astype('float32'))
        where.append(i)
    return p,np.concatenate(patch),np.concatenate(ys),where

def mm(a,b):
    return sgemm(1.,b.T,a.T).T

def fit(X,y,seed,epochs=14):
    rng=np.random.default_rng(seed)
    W=[]
    for i,j in [(X.shape[1],96),(96,64),(64,2)]:
        W.extend([rng.normal(0,np.sqrt(2/i),(i,j)).astype('float32'),np.zeros(j,'float32')])
    W[4]*=.15
    A=[np.zeros_like(w)for w in W];D=[np.zeros_like(w)for w in W]
    mean=y.mean(0);sd=y.std(0);target=(y-mean)/sd
    t=0
    for epoch in range(epochs):
        seq=rng.permutation(len(y));loss=0
        for start in range(0,len(y),1024):
            t+=1
            r=seq[start:start+1024]
            a=X[r].astype('float32')/47.-.6
            b=np.maximum(0,mm(a,W[0])+W[1])
            c=np.maximum(0,mm(b,W[2])+W[3])
            diff=mm(c,W[4])+W[5]-target[r]
            loss+=float((diff*diff).sum())
            e=diff/len(r)
            dc=mm(e,W[4].T)*(c>0)
            db=mm(dc,W[2].T)*(b>0)
            grad=[mm(a.T,db),db.sum(0),mm(b.T,dc),dc.sum(0),mm(c.T,e),e.sum(0)]
            eta=(.0015 if epoch<11 else .00045)*np.sqrt(1-.999**t)/(1-.9**t)
            for w,g,u,v in zip(W,grad,A,D):
                u*=.9;u+=.1*g; v*=.999;v+=.001*(g*g)
                w-=np.float32(eta)*u/(np.sqrt(v)+1.e-7)
        if epoch in [0,6,13]:print('fold',seed,'epoch',epoch+1,round(loss/(2*len(y)),5),flush=True)
    return W,mean,sd

def predict(X,model):
    W,mean,sd=model;ans=[]
    for i in range(0,len(X),2048):
        a=X[i:i+2048].astype('float32')/47.-.6
        b=np.maximum(0,mm(a,W[0])+W[1]);c=np.maximum(0,mm(b,W[2])+W[3])
        ans.append(np.clip((mm(c,W[4])+W[5])*sd+mean,0,[2.5,4.5]).astype('float32'))
    return np.concatenate(ans)

def dataset(tmp):
    start=perf_counter()
    pp=[p for p in docs() if (SCANS/(p+'.jpg')).exists() and valid(data(p))]
    work=[]
    with ProcessPoolExecutor(4) as pool:
        for record in pool.map(feature,pp):
            if record is None:continue
            p,X,y,idx=record
            n=len(X)//len(idx)
            q=data(p)['quire'];fold=0 if q in 'ACEGOM' else 1 if q in 'BDFHQ' else 2
            work.append((p,fold))
            np.savez(tmp/(p+'.npz'),X=X,y=y,idx=np.array(idx))
    print('data',len(work),round(perf_counter()-start,1),flush=True)
    return work

def split(args):
    tmp,work,fold=args
    XX=[];YY=[]
    for p,f in work:
        if f==fold:continue
        with np.load(tmp/(p+'.npz')) as file:
            X=file['X'];y=file['y']
        keep=y[:,0]==1
        XX.append(X[keep]);YY.append(y[keep,1:])
    X=np.concatenate(XX);y=np.concatenate(YY);del XX,YY
    model=fit(X,y,373300+fold)
    ntrain=len(X);del X,y
    tests=[];preds=[]
    W,mean,sd=model
    np.savez_compressed(B/('core_model%d.npz'%fold),*W,mean,sd)
    output={}
    for p,f in work:
        if f!=fold:continue
        with np.load(tmp/(p+'.npz')) as file:
            X=file['X'];y=file['y'];idx=file['idx']
        keep=y[:,0]==1
        est=predict(X,model)
        tests.append(y[keep,1:]);preds.append(est[keep])
        output[p]=est.reshape(len(idx),-1,2)
    a=np.concatenate(tests);b=np.concatenate(preds)
    report=dict(fold=fold,ntrain=ntrain,ntest=len(a),r_down=np.corrcoef(a[:,0],b[:,0])[0,1],r_up=np.corrcoef(a[:,1],b[:,1])[0,1])
    print(report,flush=True)
    return output,report

def test(saved):
    rows=[]
    for p,pred in saved.items():
        d=data(p);P=lineprofiles(d)
        X=np.arange(0,d['width'],5)
        U={}
        for i,z in zip(P,pred):
            lo,hi=d['lines'][i][4][2:4]
            U[i]=z[:,0],z[:,1],(X>=lo+40)&(X<hi-40)
        assert len(P)==len(pred)
        for q in chunks(d):
            if not all(j in P for j in q):continue
            m=np.logical_and.reduce([P[j][0] for j in q])
            if sum(m)<60:continue
            independent=np.logical_and.reduce([U[j][2]for j in q])
            i,j,k,l=q
            bot=U[i][0]-U[k][0]; top=U[l][1]-U[j][1]
            def balance(r,low=bot,high=top,s=0):
                ii=np.arange(max(0,-s),min(len(r),len(r)-s));ii=ii[r[ii]&r[ii+s]]
                if len(ii)<60:return None
                u,v=low[ii],high[ii+s];return np.mean((u-u.mean())*(v-v.mean()))
            row=dict(p=p,q=d['quire'],sheet=d['bifolio'],start=d['lines'][i][0],i=i,
                     network=balance(m),lines=balance(independent),measured_upper=balance(m,low=P[i][1]-P[k][1]),
                     measured_lower=balance(m,high=P[l][2]-P[j][2]))
            for s in [-20,-10,-6,-4,-2,-1,1,2,4,6,10,20]:
                row[str(5*s)]=balance(m,s=s)
            rows.append(row)
    save(B/'core_rows.tsv',rows)
    ans=[assess_sign(rows,x,k) for k in ['all','other','M','T'] for x in ['network','lines','measured_upper','measured_lower']]
    save(B/'core.tsv',ans);print(ans[:4])
    save(B/'core_shift.tsv',[assess_sign(rows,col) for col in rows[0] if col.strip('-').isnumeric()])

if __name__=='__main__':
    if '--cached' in sys.argv:
        with np.load(B/'core_predictions.npz')as f:test(dict(f))
    else:
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t); work=dataset(tmp)
            saved={};metrics=[]
            with ProcessPoolExecutor(3) as pool:
                for out,r in pool.map(split,[(tmp,work,f)for f in range(3)]):
                    saved.update(out);metrics.append(r)
            np.savez_compressed(B/'core_predictions.npz',**saved)
            save(B/'core_accuracy.tsv',metrics)
            test(saved)
