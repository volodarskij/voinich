from anchors import *
from scipy.optimize import minimize
from scipy.special import expit
from scipy.sparse import csr_matrix
def runkt(ed):
    rows,c=setup(ed);anchors={w for w,n in c.items() if n>=20}
    cases=defaultdict(list);index={}
    for r in rows:
        for i,w in enumerate(r.words):
            m=re.fullmatch('(q?o)([kt])(.+)',w)
            if not m or m[3] in ('y','ol'):continue
            if not 0<i<len(r.words)-1 or r.cuts[i-1:i+1]!=['.','.']:continue
            left,right=r.words[i-1],r.words[i+1]
            if not left or not right:continue
            feat=Counter()
            for a,u in [('L',left),('R',right)]:
                feat[a+'start'+u[:2]]=1
                feat[a+'end'+u[-2:]]=1
                if u in anchors:feat[a+'word'+u]=1
            feat['Ppos']=i/len(r.words);feat['Psecond']=int(i==1);feat['Ppenult']=int(i==len(r.words)-2)
            feat['F']=int(m[2]=='k')
            cases[r.lang,r.q,r.p,m[1],m[3]].append((m[2],feat,r.name,i,left,w,right))
    out=[];X=[];Y=[];V=[]
    for (l,q,p,x,y),v in cases.items():
        for a in v:
            if a[0]!='k':continue
            for b in v:
                if b[0]!='t' or b[2]==a[2]:continue
                for f in sorted(a[1].keys()|b[1].keys()):
                    X.append(len(out));Y.append(index.setdefault(f,len(index)));V.append(a[1][f]-b[1][f])
                out.append(dict(lang=l,q=q,p=p,x=x,y=y,k=a[2],t=b[2],kc=' '.join(a[4:]),tc=' '.join(b[4:])))
    M=csr_matrix((V,(X,Y)),shape=(len(out),len(index)))
    L=np.array([r['lang'] for r in out]);T=np.array([r['y'] for r in out]);Q=np.array([r['q'] for r in out])
    print(ed,Counter(L),Counter(T))
    for mode in ('LR','P','L','R','F'):
        A=M[:,[v for k,v in index.items() if k[0] in mode]]
        s=np.zeros(len(out))
        for l,y in sorted(set(zip(L,T))):
            mask=(L==l)&(T==y)
            B=A[(L!=l)&(T!=y)]
            def obj(w):
                h=B@w
                return np.logaddexp(0,-h).sum()+5*w@w,10*w-B.T@expit(-h)
            fit=minimize(obj,np.zeros(A.shape[1]),jac=True,method='L-BFGS-B')
            assert fit.success
            s[mask]=A[mask]@fit.x
        acc=.5+.5*np.sign(np.round(s,10))
        for r,z in zip(out,s):r[mode]=round(z,5)
        print(mode,round(acc.mean(),3),[(l,round(float(acc[L==l].mean()),3))for l in 'AB'],sum(acc[Q==q].mean()>.5 for q in set(Q)),len(set(Q)),round(np.logaddexp(0,-s).mean()/np.log(2),3))
    write(D/(ed+'_kt.tsv'),out)
for ed in ['ZL','IT']:runkt(ed)
