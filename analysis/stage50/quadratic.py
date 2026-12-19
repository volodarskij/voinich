from pathlib import Path
import numpy as np,sys,re,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc=' _oeaydiklrtnqshcpfmg'
rng=np.random.default_rng(50)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def fol(r):return int(re.search(r'\d+',r.p)[0])
def runs(book):
    groups=[];prev=None
    for r in read(book):
        r.s=' '.join(r.words)
        if r.kind not in ('P0','P1') or not all(r.words) or len(r.s)<16:
            prev=None
            continue
        if prev!=r.p or r.start:groups.append([])
        groups[-1].append(r)
        prev=None if r.end else r.p
    return [g for g in groups if len(g)>=3]
def vec(r,m):
    x=[abc.index(c) for c in r.s]
    if m=='counts':return ''.join(str(x.count(i)%2) for i in [0,*range(2,21)])
    b=''.join(f'{v:05b}' for v in x)
    if m=='pad':return b.ljust(320,'0')
    if m=='edges':return b[:40]+b[-40:]
    if m=='fold':
        a=0
        for i,v in enumerate(x):a^=v<<(5*(i%2))
        return f'{a:010b}'
    return b[:int(m[1:])] if m[0]=='L' else b[-int(m[1:]):]
def reduce2(rows,w,need=False):
    base={}
    for v in rows:
        while v:
            k=v.bit_length()-1
            if k not in base:
                base[k]=v
                break
            v^=base[k]
        if len(base)==w:break
    null=[]
    if need:
        for j in sorted(set(range(w))-base.keys()):
            m=1<<j
            for k in sorted(base):
                if (m&base[k]).bit_count()%2:m|=1<<k
            assert not any((m&x).bit_count()%2 for x in rows)
            null.append(m)
    return len(base),null
def setup(groups,m):
    s=[vec(r,m) for g in groups for r in g]
    w=len(s[0])
    x=[int(b,2) for b in s]
    g=np.repeat(np.arange(len(groups)),list(map(len,groups)))
    i=np.where(g[:-1]==g[1:])[0]
    f=np.array([fol(r) for a in groups for r in a])
    return x,w,g,i,f
from itertools import combinations
ranks=table('rank.tsv','mode n inputs contradictory_inputs rank augmented_rank max_exact')
scores=table('scores.tsv','mode book model n train_bits test_bits exact delta_vs_linear lo hi')
models=table('models.tsv','mode model bit constant linear products')
examples=table('conflicts.tsv','mode input source1 next1 output1 source2 next2 output2')
def unpack(x):return (x[:,None]>>np.arange(9,-1,-1))&1
U=unpack(np.arange(1024))
pairs=list(combinations(range(10),2))
P=np.array([U[:,a]*U[:,b] for a,b in pairs])
terms=[()]+[(a,) for a in range(45)]+list(combinations(range(45),2))
Q=np.array([np.zeros(1024,int) if not t else P[t[0]] if len(t)==1 else P[t[0]]^P[t[1]] for t in terms],dtype=np.int16)
def fit(x,y,mode):
    t=np.zeros((1024,10),np.int16)
    np.add.at(t,x,1-2*U[y])
    best=np.zeros((3,10),int)
    coef=np.zeros((3,10,3),int)
    for start in range(0,len(Q),64):
        v=(1-2*Q[start:start+64,:,None])*t
        for j in range(10):
            z=v.reshape(len(v),-1,2,1<<j,10)
            a,b=z[:,:,0].copy(),z[:,:,1].copy()
            z[:,:,0],z[:,:,1]=a+b,a-b
        for h,stop in enumerate([1,46,len(Q)]):
            if start>=stop:continue
            u=v[:stop-start].reshape(-1,10)
            idx=abs(u).argmax(0)
            val=u[idx,np.arange(10)]
            update=abs(val)>best[h]
            best[h,update]=abs(val[update])
            coef[h,update]=np.array([start+idx//1024,idx%1024,val<0]).T[update]
    result={}
    for h,name in enumerate(['linear','quad1','quad2']):
        q,k,c=coef[h].T
        pred=(U@U[k].T%2)^Q[q].T^c
        assert np.allclose((pred[x]==U[y]).mean(0),.5+best[h]/(2*len(x)))
        result[name]=pred
        for j in range(10):
            products='+'.join(f'x{pairs[a][0]+1}*x{pairs[a][1]+1}' for a in terms[q[j]]) or '-'
            models.writerow([mode,name,j+1,c[j],f'{k[j]:010b}',products])
    # Local optimization over all quadratic coefficients starting at quad2.
    pred=result['quad2'].copy()
    for j in range(10):
        q,k,c=coef[2,j]
        active=set(terms[q])
        while True:
            signs=1-2*(P^(pred[:,j]^((U@U[k])%2)^c))
            v=signs*t[:,j]
            for h in range(10):
                z=v.reshape(45,-1,2,1<<h)
                l,r=z[:,:,0].copy(),z[:,:,1].copy()
                z[:,:,0],z[:,:,1]=l+r,l-r
            a,b=np.unravel_index(abs(v).argmax(),v.shape)
            if abs(v[a,b])<=2*(pred[x,j]==U[y,j]).sum()-len(x):break
            active.symmetric_difference_update([a])
            k,c=b,int(v[a,b]<0)
            pred[:,j]=((signs[a]<0)^((U@U[k])%2)^c)
        products='+'.join(f'x{pairs[a][0]+1}*x{pairs[a][1]+1}' for a in sorted(active)) or '-'
        models.writerow([mode,'local',j+1,c,f'{k:010b}',products])
    result['local']=pred
    return result
books={b:runs(b) for b in ['ZL','IT']}
for mode in ['L10','R10','fold']:
    x,w,g,i,f=setup(books['ZL'],mode)
    names=[r.name for group in books['ZL'] for r in group]
    a=i[f[i]%3!=0]
    x=np.array(x)
    X,Y=x[a],x[a+1]
    full=np.column_stack([np.ones(1024,int),U,P.T])
    z=[int(''.join(map(str,row)),2) for row in full[X]]
    rank=reduce2(z,56)[0]
    aug=reduce2([(m<<10)|int(y) for m,y in zip(z,Y)],66)[0]
    count=np.zeros((1024,1024),int)
    np.add.at(count,(X,Y),1)
    conflict=np.where((count>0).sum(1)>1)[0]
    for k in conflict:
        j=np.where(X==k)[0][0]
        l=np.where((X==k)&(Y!=Y[j]))[0][0]
        examples.writerow([mode,f'{k:010b}',names[a[j]],names[a[j]+1],f'{Y[j]:010b}',names[a[l]],names[a[l]+1],f'{Y[l]:010b}'])
    ranks.writerow([mode,len(X),len(set(X)),len(conflict),rank,aug,count.max(1).sum()/len(X)])
    assert aug==rank+10
    freq=count.sum(0)/len(X)
    preds=fit(X,Y,mode)
    preds['majority']=np.tile(U[Y].mean(0)>.5,(1024,1))
    preds['modal']=np.tile(U[freq.argmax()],(1024,1))
    preds['conditional']=U[(count+32*freq).argmax(1)]
    for book,groups in books.items():
        v,w,g,i,f=setup([r for r in groups if fol(r[0])%3==0],mode)
        v=np.array(v)
        x,y=v[i],U[v[i+1]]
        fs=f[i]
        ids=np.unique(fs)
        boot=rng.integers(len(ids),size=(5000,len(ids)))
        base=(preds['linear'][x]==y).mean(1)
        for label,p in preds.items():
            ok=p[x]==y
            gain=ok.mean(1)-base
            s=np.array([[gain[fs==h].sum(),(fs==h).sum()] for h in ids])
            bs=s[boot].sum(1)
            ci=np.percentile(bs[:,0]/bs[:,1],[2.5,97.5])
            scores.writerow([mode,book,label,len(x),(p[X]==U[Y]).mean(),ok.mean(),ok.all(1).mean(),gain.mean(),*ci])
