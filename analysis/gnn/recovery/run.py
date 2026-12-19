"""Link recovery on partially observed, undirected transformer neighbourhoods."""
import sys,math,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import *
from train import tensor,torch,nn,F
sys.path.pop(0)
MODES=['form','graph','hybrid']
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a):
        r=[i+1]
        for j,y in enumerate(b):r.append(min(r[-1]+1,row[j+1]+1,row[j]+(x!=y)))
        row=r
    return row[-1]
def common(a,b):
    for i,(x,y) in enumerate(zip(a,b)):
        if x!=y:return i
    return min(len(a),len(b))
def pair(a,b):
    p,q=common(a,b),common(a[::-1],b[::-1])
    d=distance(a,b)
    m=max(len(a),len(b))
    return [p/m,q/m,d/m,d==1,len(a)==len(b),abs(len(a)-len(b))/5,
            p>=1,q>=1,p>=2,q>=2,p>=3,q>=3]
def data(partition=69103):
    w=words()
    i,j=np.triu_indices(len(w),1)
    x=tensor(features())
    e=tensor(np.array([pair(w[a],w[b]) for a,b in zip(i,j)]))
    labels=(edges()[i,j]>0).astype(int)
    split=np.random.default_rng(partition).permutation(len(i))%5
    return w,torch.tensor(i),torch.tensor(j),x,e,labels,split
def visible(i,j,y,allow):
    n=len(words())
    a=np.zeros((n,n))
    keep=allow&(y==1)
    a[i[keep],j[keep]]=1
    a=a+a.T
    overlap=a@a
    d=a.sum(1)
    ratio=overlap/np.maximum(d[:,None]+d[None]-overlap,1)
    h=tensor(a/np.maximum(d[:,None],1))
    return h,tensor(np.stack([overlap,ratio],axis=-1)[i,j])
class Net(nn.Module):
    def __init__(self,mode,d,p):
        super().__init__()
        self.mode=mode
        self.embed=nn.Sequential(nn.Linear(d,24),nn.GELU())
        self.steps=nn.ModuleList([nn.Sequential(nn.Linear(48,24),nn.GELU(),nn.Dropout(.15)) for _ in range(2)])
        self.decode=nn.Sequential(nn.Linear(48+p+2,32),nn.GELU(),nn.Dropout(.1),nn.Linear(32,1))
    def forward(self,x,adj,i,j,extra,struct):
        h=self.embed(x)
        for f in self.steps:
            msg=adj@h if self.mode!='form' else h
            h=h+f(torch.cat([h,msg],1))
        s=struct if self.mode=='hybrid' else struct*0
        v=torch.cat([(h[i]-h[j]).abs(),h[i]*h[j],extra,s],1)
        return self.decode(v).flatten()
def fit(mode,seed,x,train,test):
    torch.manual_seed(seed)
    model=Net(mode,x.shape[1],test[3].shape[1])
    opt=torch.optim.AdamW(model.parameters(),lr=.006,weight_decay=.03)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=100,eta_min=.0006)
    rng=np.random.default_rng(931)
    for t in range(25):
        for z in rng.permutation(4):
            args,y=train[z]
            logit=model(x,*args)
            loss=.5*(F.softplus(-logit[y]).mean()+F.softplus(logit[~y]).mean())
            opt.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),2.)
            opt.step();schedule.step()
    model.eval()
    with torch.no_grad():return model(x,*test).numpy().astype('d')

def build(f,i,j,e,y,split):
    tr=[]
    for group in range(5):
        avail=(split!=f)&(split!=group)
        adj,st=visible(i,j,y,avail)
        ix=split==group
        args=adj,i[ix],j[ix],e[ix],st[ix]
        if group==f:test=args
        else:tr.append((args,torch.tensor(y[ix],dtype=torch.bool)))
    return tr,test
def evaluate(scores,y):
    # For a tie of size m containing b positives, E[I_r * previous positives within tie]
    # equals (r-1)b(b-1)/(m(m-1)).
    ix=np.argsort(-scores,kind='stable')
    sorted_y=y[ix]
    a=np.r_[0,np.flatnonzero(np.diff(scores[ix]))+1]
    sizes=np.diff(np.r_[a,len(ix)])
    positives=np.add.reduceat(sorted_y,a)
    start,m,b,prev=[np.repeat(z,sizes) for z in (a,sizes,positives,positives.cumsum()-positives)]
    pos=np.arange(len(ix))
    hit=b/m
    ap=(hit*(1+prev+(pos-start)*(b-1)/np.maximum(1,m-1))/(1+pos)).sum()/sum(y)
    ranks=np.empty(len(ix));ranks[ix]=start+(m+1)/2
    prob=np.empty(len(ix));prob[ix]=np.clip((20-start)/m,0,1)
    return dict(ap=ap,top20=hit[:20].sum(),topK=hit[:sum(y)].sum()),ranks,prob
def run(f,partition=69103,dest=HERE):
    w,i,j,x,e,y,split=data(partition)
    tr,te=build(f,i,j,e,y,split)
    ix=split==f
    stats=[]
    results=[dict(fold=f,word_a=w[a],word_b=w[b],actual=int(q)) for a,b,q in zip(i[ix],j[ix],y[ix])]
    for mode in ['common',*MODES]:
        v=te[-1][:,0].numpy() if mode=='common' else np.mean([fit(mode,s,x,tr,te) for s in SEEDS[:3]],axis=0)
        val,r,p=evaluate(v,y[ix])
        stats.append(dict(fold=f,method=mode,n=int(ix.sum()),positives=int(y[ix].sum()),**val))
        for row,s,k,t in zip(results,v,r,p):row.update({mode:s,mode+'_rank':k,mode+'_selected':t})
    if partition==69103:write(dest/f'fold{f}.tsv',results)
    write(dest/f'scores{partition}_{f}.tsv',stats)
    print(f,'done',flush=True)
def all_folds(jobs):
    import subprocess,os
    from concurrent.futures import ThreadPoolExecutor
    def job(f):
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        subprocess.run([sys.executable,'-B',str(HERE/'run.py'),'fold',str(f)],env=env,check=True)
    with ThreadPoolExecutor(jobs) as pool:list(pool.map(job,range(5)))
    for name,out in [('scores','scores'),('fold','pairs')]:
        paths=[HERE/f'{name}{k}.tsv' for k in range(5)] if name=='fold' else [HERE/f'scores69103_{k}.tsv' for k in range(5)]
        rs=[r for p in paths for r in read(p)]
        write(HERE/f'{out}.tsv',rs)
        for p in paths:p.unlink()
        if name=='scores':
            for mode in ['common',*MODES]:
                vals=np.array([[float(r[c]) for c in ['ap','top20','topK']] for r in rs if r['method']==mode])
                print(mode,vals.mean(0)[0],vals.sum(0)[1:])
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='fold':run(int(sys.argv[2]))
    else:all_folds(int(sys.argv[1]) if len(sys.argv)>1 else 3)
