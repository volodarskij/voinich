from repeat import *
from scipy.optimize import minimize
from scipy.special import expit
def build(ed,j):
    w,l,s,p=corpus(ed,j)
    meta={r.name:r for r in read(ed or 'ZL',join=j) if r.kind=='P0'}
    counts=defaultdict(Counter)
    for u,(page,q,line,k) in zip(w,l):
        counts[page].update(re.findall('([kd])a',u))
        counts[line].update(re.findall('([kd])a',u))
    rows=[]
    for n in (1,2):
        for i in s[n]:
            seq=' '.join(w[i:i+n])
            a=re.fullmatch(r'ol( ?)([kd])(aiin|ain|ar|al)',seq)
            if not a:continue
            space,z,end=a.groups()
            page,q,line,k=l[i];r=meta[line]
            rows.append(dict(line=line,q=q,page=page,text=seq,lang=r.lang,hand=r.hand,ill=r.ill,space=int(bool(space)),end=end,k=int(z=='k')))
    for row in rows:
        rest=counts[row['page']]-counts[row['line']]
        for other in rows:
            if other['page']==row['page'] and other['line']!=row['line'] and other['end']=='aiin':
                rest['k' if other['k'] else 'd']-=1
        row['ratio']=np.log((rest['k']+1)/(rest['d']+1))
    return rows
def model(rows,keys,fake=False):
    Q=np.array([r['q'] for r in rows])
    X=np.column_stack([np.ones(len(rows))]+[np.array([r[k] for r in rows]) if k in ('ratio','space') else np.array([[int(r[k]==v)for v in sorted(set(t[k] for t in rows))] for r in rows]) for k in keys])
    y=np.array([int(r['ratio']>0) if fake else r['k'] for r in rows])
    pred=np.zeros(len(y))
    for q in sorted(set(Q)):
        A=X[Q!=q];b=y[Q!=q]
        def obj(v):
            h=A@v
            return np.logaddexp(0,h).sum()-b@h+.5*v@v,A.T@(expit(h)-b)+v
        fit=minimize(obj,np.zeros(A.shape[1]),jac=True,method='L-BFGS-B')
        assert fit.success
        pred[Q==q]=expit(X[Q==q]@fit.x)
    return pred,-np.log2(np.where(y,pred,1-pred)).mean(),np.mean((pred>=.5)==y)
for ed,j in [(None,False),('ZL',False),('ZL',True),('IT',False)]:
    rows=build(ed,j)
    for main in (True,False):
        subset=[r for r in rows if (r['end']=='aiin')==main]
        print(ed,j,main,len(subset),Counter((r['lang'],r['space'],r['k']) for r in subset))
        keys=['lang','hand','ill','space','end']
        for name,cols in [('prior',[]),('language',['lang']),('layout',keys),('local',keys+['ratio']),('fake0',keys),('fake1',keys+['ratio'])]:
            p,loss,acc=model(subset,cols,name.startswith('fake'))
            for r,t in zip(subset,p):r[name]=round(t,4)
            print(name,round(loss,4),round(acc,3),end=' ')
        print()
    write(D/((ed or 'strict')+('_joined' if j else '')+'_model.tsv'),rows)
