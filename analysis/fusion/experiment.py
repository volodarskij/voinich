from pathlib import Path
import numpy as np,csv,sys,json
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'recurrence'))
from baseline import features,read,fold
def save(n,h,r):
    with (D/(n+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(h.split());out.writerows(r)
def sig(z):return 1/(1+np.exp(-z))
def loss(y,p):return -np.log2(np.where(y,p,1-p))
def static(z,y,i):
    # For each page and type, posterior before observing the current answer.
    p=sig(z[:,None]+np.arange(-2,3)*.75)
    loglik=np.log(np.where(y[:,None],p,1-p))
    a=np.zeros_like(loglik)
    for k in np.unique(i):
        t=np.flatnonzero(i==k)
        a[t[1:]]=loglik[t[:-1]].cumsum(0)
    w=np.exp(a-a.max(1,keepdims=True))*[1,4,6,4,1]
    return (p*w).sum(1)/w.sum(1)
def train(rows,y,f):
    ids={};idx=np.array([[ids.setdefault((j,v),len(ids)) for j,v in enumerate(r[0])] for r in features(rows)])
    outputs=[]
    for j in range(4):
        t=f!=j;xx=idx[t];n=xx.shape[1];flat=xx.ravel()
        scale=4+.25*np.bincount(flat,minlength=len(ids))
        w=v=np.zeros(len(ids))
        for it in range(100):
            err=sig(v[xx].sum(1))-y[t]
            g=np.bincount(flat,np.repeat(err,n),minlength=len(ids))+4*v
            new=v-g/(scale*n)
            v=new+it/(it+3)*(new-w);w=new
        outputs.append(w[idx].sum(1))
    return outputs
meta=read('visualcode/pages.tsv');names=[r['page'] for r in meta];idx={p:i for i,p in enumerate(names)}
P=len(meta)
G=np.zeros((P,64,5))
for r in read('visualcode/cells.tsv'):
    G[idx[r['page']],8*int(r['row'])+int(r['col'])]=[float(r[k]) for k in ('samples','red','green','blue','dark')]
def visuals():
    x={}
    x['color']=np.sqrt([[float(r[k] or 0) for k in ('red','green','blue','dark')] for r in meta])
    x['counts']=np.log1p([[float(r[k] or 0) for k in ('drawing','paint','samples')] for r in meta])
    x['objects']=np.array([[int(r[k]==v) for k in ('heads','blueHead','redHead','sides','root') for v in ('0','1','2')]+[int(r['stars'] or 0)/16,r['fill'].count('1')/8] for r in meta])
    x['grid']=np.sqrt((G/np.maximum(G[:,:,0:1].sum(1,keepdims=True),1)).reshape(P,-1))
    x['meta']=np.array([[int(r[k]==v) for k in ('hand','section') for v in sorted(set(a[k] for a in meta))] for r in meta])
    return x
def kernels(tr):
    out={}
    for k,v in visuals().items():
        a=v-v[tr].mean(0)
        K=a@a.T;out[k]=K/K.diagonal()[tr].mean()
    out['all']=sum(out[k] for k in ('color','counts','objects','grid'))/4
    a=out['all'];d=a.diagonal()
    out['rbf']=np.exp(-np.maximum(0,d[:,None]+d[None,:]-2*a)/2)
    out['combined']=(a+out['meta'])/2
    return out
def metrics(book,tag,ref,k,y,p,p0,qs):
    d=loss(y,p0)-loss(y,p);hit=((p>=.5)==y)*1.;diff=hit-((p0>=.5)==y)
    g=np.array([[d[qs==q].sum(),diff[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
    b=g[np.random.default_rng(75).integers(len(g),size=(4000,len(g)))].sum(1)
    ci=np.quantile(b[:,:2]/b[:,2:],[.025,.975],axis=0).T.ravel()
    scores.append([book,tag,ref,k,len(y),*np.round([loss(y,p).mean(),hit.mean(),d.mean(),diff.mean(),*ci],6),int(diff.sum())])
    if k=='QD':
        for j in range(4):
            t=np.array([fold(q)==j for q in qs])
            folds.append([book,tag,ref,j,sum(t),round(d[t].mean(),6),int(diff[t].sum())])
def run(book):
    rows=read('modifiers/'+book+'.tsv');old=read('recurrence/'+book+'.tsv')
    assert all(r[k]==o[k] for r,o in zip(rows,old) for k in ('page','line','word','kind','bit'))
    y=np.array([int(r['bit']) for r in rows]);qs=np.array([r['quire'] for r in rows])
    f=np.array([fold(q) for q in qs]);ii=np.array([idx[r['page']] for r in rows]);kinds=np.array([r['kind'] for r in rows])
    group=2*ii+(kinds=='D')
    trained=train(rows,y,f)
    zs=defaultdict(lambda:np.zeros(len(y)))
    for j,z in enumerate(trained):
        tr=np.array([fold(r['quire'])!=j for r in meta])
        assert np.all(tr[ii]==(f!=j))
        K=kernels(tr)
        zs['text'][f==j]=z[f==j]
        for kind in 'QD':
            t=kinds==kind;pred=sig(z[t])
            u=np.bincount(ii[t],y[t]-pred,minlength=P)
            h=np.bincount(ii[t],pred*(1-pred),minlength=P)
            weight=np.sqrt(h[tr])
            for label,k in K.items():
                for penalty in ([2,8,32] if label=='all' else [8]):
                    A=k[tr][:,tr]
                    beta=np.linalg.solve(np.eye(tr.sum())*penalty+weight[:,None]*A*weight,weight*(A@u[tr]))
                    shift=k[:,tr]@(u[tr]-weight*beta)/penalty
                    test=t&(f==j)
                    zs[label+('' if penalty==8 else str(penalty))][test]=z[test]+shift[ii[test]]
    ps={k:sig(z) for k,z in zs.items()}
    ps.update({k+'_memory':static(z,y,group) for k,z in zs.items()})
    for key,col in [('text','base'),('text_memory','page_static')]:
        assert max(abs(ps[key]-[float(r[col]) for r in old]))<1e-6
    for label,p in ps.items():
        ref='text_memory' if label.endswith('_memory') else 'text'
        for k in ('QD','Q','D'):
            t=np.isin(kinds,list(k))
            metrics(book,label,ref,k,y[t],p[t],ps[ref][t],qs[t])
        if label.startswith('combined'):
            other=label.replace('combined','meta')
            metrics(book,label,other,'QD',y,p,ps[other],qs)
    save(book,'page line word kind bit '+' '.join(ps),[[r['page'],r['line'],r['word'],r['kind'],y[i],*[round(p[i],7) for p in ps.values()]] for i,r in enumerate(rows)])
if __name__=='__main__':
    scores=[];folds=[]
    for b in ('ZL','IT'):run(b)
    save('scores','book model ref kind n bits accuracy gain deltaAcc gainLow gainHigh accLow accHigh hits',scores)
    save('folds','book model ref fold n gain hits',folds)
