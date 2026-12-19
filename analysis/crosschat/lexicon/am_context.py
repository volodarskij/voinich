from lex import *
from scipy.sparse import csr_matrix
from scipy.special import softmax,logsumexp
from scipy.optimize import minimize
from scipy.stats import rankdata
suffix=['r','l','in','iin','m']
def build(ed):
    items=[];c=Counter();line=Counter()
    for r in read(ed):
        if r.kind!='P0':continue
        for i,w in enumerate(r.words):
            m=re.fullmatch('(.+a|a)(iin|in|r|l|m)',w)
            if not m:continue
            u,t=m.groups();c[r.p,u,t]+=1;line[r.name,u,t]+=1
            if not i or not r.words[i-1] or r.cuts[i-1]!='.':continue
            prev=r.words[i-1]
            prev2=r.words[i-2] if i>1 and r.cuts[i-2]=='.' else ''
            items.append(dict(q=r.q,p=r.p,line=r.name,i=i+1,lang=r.lang,stem=u,t=t,prev=prev,prev2=prev2,end=int(i==len(r.words)-1)))
    X=[];Y=[];V=[];keys={}
    for i,r in enumerate(items):
        u=r['stem']
        z={'0bias':1,'0lang'+r['lang']:1,'0stem'+u:1,'0first'+u[:2]:1,'0last'+u[-2:]:1,'0end':r['end']}
        for j,f in enumerate(['prev','prev2']):
            v=r[f]
            if not v:continue
            for label,b in [('a',v[0]),('b',v[-1]),('c',v[:2]),('d',v[-2:]),('e',v)]:
                z[str(j+1)+label+b]=1
        for t in suffix[:-1]:
            z['3'+t]=np.log1p(c[r['p'],u,t]-line[r['line'],u,t])
        for k,b in z.items():
            X.append(i);Y.append(keys.setdefault(k,len(keys)));V.append(b)
    return items,csr_matrix((V,(X,Y))),keys
def run(ed):
    items,A,keys=build(ed)
    Q=np.array([r['q']for r in items]);end=np.array([r['end'] for r in items],bool)
    t=np.array([suffix.index(r['t']) for r in items]);T=np.eye(5)[t,:4]
    print(ed,'counts',np.bincount(t[end]))
    for mode in ('0','01','012','0123'):
        X=A[:,[i for k,i in keys.items()if k[0] in mode]]
        P=np.zeros_like(T)
        for q in sorted(set(Q[end])):
            train=(Q!=q)&(t!=4);test=(Q==q)&end
            B=X[train];y=T[train]
            def obj(v):
                w=v.reshape(-1,4);h=B@w
                return logsumexp(h,axis=1).sum()-(h*y).sum()+5*v@v,(B.T@(softmax(h,axis=1)-y)).ravel()+10*v
            fit=minimize(obj,np.zeros(4*X.shape[1]),jac=True,method='L-BFGS-B')
            assert fit.success
            P[test]=softmax(X[test]@fit.x.reshape(-1,4),axis=1)
        valid=end&(t!=4)
        print(mode,'acc',round(np.mean(P[valid].argmax(1)==t[valid]),4),'bits',round(-np.log2((P[valid]*T[valid]).sum(1)).mean(),4))
        s=P[:,2:].sum(1)
        groups=defaultdict(list)
        for i in np.where(end)[0]:
            r=items[i];groups[r['p'],r['stem']].append(i)
            r['n'+mode]=round(s[i],6)
            if mode=='0123':
                for k,v in zip(suffix,P[i]):r['prob_'+k]=round(v,5)
        if mode=='0123':continue
        for a,b in [([2,3],[0,1]),([3],[0,1]),([4],[0,1]),([4],[3])]:
            stats=defaultdict(list)
            for (p,u),ids in groups.items():
                vals=[np.sign(s[i]-s[j]) for i in ids for j in ids if t[i] in a and t[j] in b]
                if vals:stats[items[ids[0]]['q']].append(np.mean(vals))
            vals=[v for vs in stats.values()for v in vs]
            mat=np.array([[sum(v),len(v)]for v in stats.values()])
            rng=np.random.default_rng(815)
            sim=mat[rng.integers(len(mat),size=(9999,len(mat)))].sum(1)
            print(a,b,len(vals),np.round(.5+.5*np.r_[np.mean(vals),np.quantile(sim[:,0]/sim[:,1],[.025,.975])],3))
    write(D/(ed+'_am_context.tsv'),[r for r in items if r['end']])
for ed in ['ZL','IT']:run(ed)
