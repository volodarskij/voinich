from lex import *
from scipy.optimize import minimize
from scipy.special import expit
from scipy.sparse import csr_matrix
def build():
    meta={r.name:r for r in read('ZL') if r.kind=='P0'}
    by=defaultdict(list)
    for p in load(D/'vertical_points.tsv'):by[p['page']].append(p)
    out=[];features=[];cols={}
    for page,ps in by.items():
        ps.sort(key=lambda t:(meta[t['line']].line,float(t['x'])))
        hist=[0]+np.cumsum([int(t['k'])for t in ps]).tolist()
        for i,p in enumerate(ps):
            r=meta[p['line']];mask=p['mask'];a,b=mask.split('_')
            j=max(0,i-3)
            z={'bias':1,'pagehist':(2*hist[j]-j)/(j+8),'x':float(p['x'])/2000,'line':min(1,r.line/40),'start':int(r.start),'end':int(r.end)}
            for k,v in [('lang',r.lang),('ill',r.ill),('hand',r.hand),('pre',a),('post',b),('mask',mask),('langpre',r.lang+a),('langpost',r.lang+b)]:
                z[k+'='+v]=1
            info=dict(q=r.q,page=page,line=r.name,x=p['x'],mask=mask,k=int(p['k']))
            for d in (1,2,3):
                if i<d:
                    info['g'+str(d)]='none';continue
                t=ps[i-d];same=t['line']==p['line'];g='row' if same else 'break'
                info['g'+str(d)]=g
                if d==1:
                    info.update(prev=t['word'],repeat=int(t['mask']==mask),delta=round(float(p['x'])-float(t['x'])),gap=r.line-meta[t['line']].line)
                f=str(d)+g;u,v=t['mask'].split('_')
                z[f]=1;z[f+'pre'+u]=1;z[f+'post'+v]=1;z[f+'equal']=int(mask==t['mask'])
                if same:z[f+'dx']=abs(float(p['x'])-float(t['x']))/2000
                z['!'+f]=2*int(t['k'])-1
            for key in ('prev','repeat','delta','gap'):info.setdefault(key,'')
            features.append(z);out.append(info)
    X=[];Y=[];V=[]
    for i,z in enumerate(features):
        for k,v in z.items():
            X.append(i);Y.append(cols.setdefault(k,len(cols)));V.append(v)
    return out,csr_matrix((V,(X,Y))),cols
def fit(A,Q,y):
    s=np.zeros(len(y))
    for q in sorted(set(Q)):
        test=Q==q;B=A[~test];b=y[~test]
        def fun(w):
            h=B@w
            return np.logaddexp(0,h).sum()-b@h+2*w@w,B.T@(expit(h)-b)+4*w
        res=minimize(fun,np.zeros(A.shape[1]),method='L-BFGS-B',jac=True)
        assert res.success
        s[test]=A[test]@res.x
    return s
def report(label,gain,sel,Q):
    rng=np.random.default_rng(216)
    mat=np.array([[gain[sel&(Q==q)].sum(),sum(sel&(Q==q))]for q in sorted(set(Q[sel]))])
    sims=mat[rng.integers(len(mat),size=(9999,len(mat)))].sum(1)
    print(label,sum(sel),sum(mat[:,0]>0),len(mat),np.round([gain[sel].mean(),*np.quantile(sims[:,0]/sims[:,1],[.025,.975])],5))
if __name__=='__main__':
    out,A,cols=build()
    Q=np.array([r['q']for r in out]);y=np.array([r['k']for r in out])
    def select(n):
        return A[:,[i for k,i in cols.items() if not k.startswith('!') or int(k[1])<=n]]
    def loss(n,target,name):
        s=fit(select(n),Q,target)
        for r,v in zip(out,s):r[name]=round(expit(v),7)
        return np.logaddexp(0,(1-2*target)*s)/np.log(2)
    losses=[loss(n,y,'p'+str(n)) for n in range(4)]
    for d in (1,2,3):
        gain=losses[d-1]-losses[d]
        for g in ['row','break']:
            sel=np.array([r['g'+str(d)]==g for r in out])
            report(str(d)+g,gain,sel,Q)
            if d==1:
                report(g+' different',gain,sel&np.array([r['repeat']==0 for r in out]),Q)
                for k,sub in [('near',np.array([r['delta']!='' and r['delta']<=450 for r in out])),('far',np.array([r['delta']!='' and r['delta']>450 for r in out]))] if g=='row' else [('next',np.array([r['gap']==1 for r in out]))]:
                    report(k,gain,sel&sub,Q)
    sel=np.array([r['g1']=='break' for r in out])
    fake=y.copy();fake[sel]=np.roll(y,1)[sel]
    report('artificial',loss(0,fake,'f0')-loss(1,fake,'f1'),sel,Q)
    write(D/'memory.tsv',out)
