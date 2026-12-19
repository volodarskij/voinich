from lex import *
from scipy.optimize import minimize
from scipy.special import softmax,logsumexp
from scipy.sparse import csr_matrix
def build(ed):
    meta={r.name:r for r in read(ed) if r.kind=='P0'}
    margins=defaultdict(dict)
    for t in load(D/(ed+'_margin.tsv')):margins[t['p']][t['line']]=float(t['x'])
    rows=[];feat=[]
    for t in load(D/(ed+'_runway.tsv')):
        r=meta.get(t['line'])
        if not r or len(r.words)<2 or r.words[-1]!=t['word'] or not r.words[-2]:continue
        others=[v for k,v in margins[r.p].items() if k!=r.name]
        if len(others)<3:continue
        room=np.quantile(others,.9)-float(t['pre_x'])
        x=t['stem'];s=r.ill;h=r.hand+r.lang;u=r.words[-2]
        row=dict(line=r.name,p=r.p,q=r.q,sheet=fol(r.p)['bifolio'] or r.q,hand=h,sec=s,stem=x,suffix=t['suffix'],room=round(room,5))
        rows.append(row)
        f={'0':1,'0h'+h:1,'0x'+x:1,'0u'+u[-2:]:1,'0z'+x[-2:]:1,'0l'+r.lang:1,'0n':min(len(r.words),20)/10,'0start':int(r.start),'0end':int(r.end),'0len':len(x)/3,'1room':float(np.clip(room*10,-1,3)),'1x':float(t['pre_x']),'1bin'+str(np.digitize(room,[.025,.05,.075,.1,.15,.25])):1,'2s'+s:1,'3stem'+s+x:1,'3room'+s:float(np.clip(room*10,-1,3)),'3end'+s:int(r.end)}
        feat.append(f)
    c=Counter((r['hand'],r['sec'])for r in rows);multi=Counter(h for (h,s),v in c.items()if v>=20)
    for r in rows:r['test']=int(multi[r['hand']]>=2 and c[r['hand'],r['sec']]>=20)
    keys=sorted(set().union(*feat))
    X=csr_matrix(np.array([[f.get(k,0)for k in keys]for f in feat]))
    return rows,X,keys
def run(ed):
    rows,X,keys=build(ed)
    labels=['m','r','l','in','iin']
    Y=np.eye(5)[[labels.index(r['suffix']) for r in rows]]
    fake=np.eye(5)[['HBSPT'.find(r['sec'])%5 for r in rows]]
    sheets=np.array([r['sheet']for r in rows])
    select=np.array([bool(r['test'])for r in rows])
    print(ed,len(rows),sum(select),len(set(sheets[select])),Counter((r['hand'],r['sec'])for r in rows if r['test']))
    folds={s:i%6 for i,s in enumerate(sorted(set(sheets)))}
    fold=np.array([folds[s]for s in sheets])
    losses=[]
    for mode,y,name in [(0,Y,'text'),(1,Y,'room_base'),(2,Y,'section'),(3,Y,'specific'),(1,fake,'fake0'),(3,fake,'fake1')]:
        A=X[:,[j for j,k in enumerate(keys) if int(k[0])<=mode]]
        pred=np.zeros_like(Y)
        for i in range(6):
            sel=fold==i;B=A[~sel];b=y[~sel]
            def obj(v):
                w=v.reshape(-1,5);h=B@w
                return logsumexp(h,axis=1).sum()-(h*b).sum()+2*v@v,(B.T@(softmax(h,axis=1)-b)).ravel()+4*v
            fit=minimize(obj,np.zeros(A.shape[1]*5),jac=True,method='L-BFGS-B',options={'ftol':1e-8})
            assert fit.success
            pred[sel]=softmax(A[sel]@fit.x.reshape(-1,5),axis=1)
        loss=-np.log2((y*pred).sum(1));losses.append(loss)
        for r,l,p in zip(rows,loss,pred):
            r[name]=round(l,6);r[name+'_guess']=labels[p.argmax()]
        print(name,round(loss[select].mean(),5),round(np.mean(pred[select].argmax(1)==y[select].argmax(1)),4))
    rng=np.random.default_rng(16)
    for left,right in [(0,1),(1,2),(1,3),(4,5)]:
        gains=losses[left]-losses[right]
        mat=np.array([[gains[select&(sheets==s)].sum(),sum(select&(sheets==s))] for s in sorted(set(sheets[select]))])
        sims=mat[rng.integers(len(mat),size=(9999,len(mat)))].sum(1)
        print(left,right,np.round(np.r_[gains[select].mean(),np.quantile(sims[:,0]/sims[:,1],[.025,.975])],4),sum(mat[:,0]>0))
    write(D/(ed+'_sections.tsv'),rows)
if __name__=='__main__':
    for e in ('ZL','IT'):run(e)
