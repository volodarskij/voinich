from lex import *
from scipy.optimize import minimize
from scipy.special import expit
from itertools import product

def features(r,j):
    w=r.words;n=len(w)
    z={'pos':j/max(n-1,1),'line':min(r.line,20)/20,'start':r.start,'end':r.end,'n':n/10}
    for a,d in [('L',j),('R',n-j-1)]:
        z[a+str(min(3,d))]=1
    for d in (-2,-1,1,2):
        if not 0<=j+d<n:continue
        u=w[j+d]
        if not u:continue
        pref=str(d)+':'
        for k,v in [('len',len(u)/5),('e',u.count('e')),('i',u.count('i')),('s'+u[:1],1),('t'+u[-1:],1),('s2'+u[:2],1),('t2'+u[-2:],1)]:
            z[pref+k]=v
    return z
def test(ed,rule):
    pages=defaultdict(lambda:defaultdict(list))
    for r in read(ed):
        if r.kind!='P0':continue
        for j,u in enumerate(r.words):
            if u:pages[r.q,r.p][u].append((features(r,j),r.name+'_'+str(j+1)))
    data=[]
    for (q,p),c in pages.items():
        for u in sorted(c):
            for v,t in edit(u).items():
                if t!=rule or len(u)<=len(v) or v not in c:continue
                for (a,i),(b,j) in product(c[u],c[v]):
                    if i.split("_")[0]==j.split("_")[0]:continue
                    data.append((q,p,u,v,i,j,{k:a.get(k,0)-b.get(k,0) for k in a.keys()|b.keys()}))
    keys=sorted(k for k in set().union(*(d[-1].keys() for d in data)) if ":" not in k or k.split(":")[1] in ("len","e","i"))
    X=np.array([[d[-1].get(k,0) for k in keys] for d in data])
    Q=np.array([d[0] for d in data])
    out=[dict(zip(('q','p','long','short','long_at','short_at'),d[:-1])) for d in data]
    def run(mode):
        cols=[i for i,k in enumerate(keys) if ':' not in k or int(k.split(':')[0]) in {'pos':[],'near':[1,-1],'far':[2,-2],'fake':[1,-1]}[mode]]
        A=X[:,cols].copy();g=Q
        if mode=='fake':
            y=np.sign(X[:,keys.index('-1:len')]);A=A[y!=0]*y[y!=0,None];g=g[y!=0]
        if mode=="near":
            fit0=minimize(lambda w: (np.logaddexp(0,-A@w).sum()+100*w@w,200*w-A.T@expit(-A@w)),np.zeros(len(cols)),jac=True,method="L-BFGS-B")
            print([(keys[k],round(float(w),3)) for k,w in zip(cols,fit0.x)])
        scores=np.zeros(len(A))
        for q in sorted(set(g)):
            B=A[g!=q]
            def obj(w):
                h=B@w
                return np.logaddexp(0,-h).sum()+100*w@w,200*w-B.T@expit(-h)
            fit=minimize(obj,np.zeros(len(cols)),jac=True,method='L-BFGS-B')
            assert fit.success
            scores[g==q]=A[g==q]@fit.x
        loss=np.logaddexp(0,-scores)/np.log(2)
        print(ed,rule,mode,len(A),len(set(g)),round(np.mean(.5+.5*np.sign(scores)),4),round(loss.mean(),5))
        if mode!='fake':
            for row,s in zip(out,scores):row[mode]=round(expit(s),6)
        return loss
    a=run('pos');b=run('near');run('far');run('fake')
    print('gain',round((a-b).mean(),5),'positive quires',sum((a-b)[Q==q].mean()>0 for q in set(Q)))
    write(D/(ed+'_'+rule[0]+'_apart.tsv'),out)
for ed in ['ZL','IT']:
    for rule in ['e~','i']:test(ed,rule)
