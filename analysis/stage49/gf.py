from pathlib import Path
import numpy as np,sys,re,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc=' _oeaydiklrtnqshcpfmg'
rng=np.random.default_rng(49)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
rankfile=table('rank.tsv','book mode sample N cols rank nullity input_rank output_rank rank_gain control_min control_max')
kernel=table('kernel.tsv','book mode sample vector test_violations test_N')
models=table('models.tsv','mode bit intercept coefficients train_accuracy')
scores=table('scores.tsv','book mode N train bit_base bit_model exact_base exact_model gain_lo gain_hi null_mean p')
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
def check(book,groups,m):
    x,w,g,i,f=setup(groups,m)
    def pair(a,b):return [(1<<(2*w))|(x[j]<<w)|x[k] for j,k in zip(a,b)]
    test=pair(i[f[i]%3==0],i[f[i]%3==0]+1)
    for label,a in [('single',np.arange(len(x))),('pairs',i)]:
        a=a[f[a]%3!=0]
        if label=='pairs':
            z=pair(a,a+1)
            cols=2*w+1
            ri=reduce2([(1<<w)|x[j] for j in a],w+1)[0]
            ro=reduce2([(1<<w)|x[j+1] for j in a],w+1)[0]
            control=[]
            for _ in range(9 if m=='pad' else 39):
                order=np.argsort(g+rng.random(len(g)))
                control.append(reduce2(pair(order[a],order[a+1]),cols)[0])
            target=test
        else:
            cols=w+1
            z=[(1<<w)|x[j] for j in a]
            target=[(1<<w)|v for v,h in zip(x,f) if h%3==0]
            ri=ro=0
            control=['-']
        rank,null=reduce2(z,cols,True)
        for mask in null:
            kernel.writerow([book,m,label,format(mask,f'0{cols}b'),sum((mask&v).bit_count()%2 for v in target),len(target)])
        rankfile.writerow([book,m,label,len(z),cols,rank,len(null),ri,ro,rank-ri,min(control),max(control)])
        print(book,m,label,len(z),cols,rank,ri,ro,min(control),max(control))
books={b:runs(b) for b in ['ZL','IT']}
for b,gs in books.items():
    for m in ['L80','R80','edges','counts','L10','R10','fold']:check(b,gs,m)
for b,gs in books.items():
    chunks=[]
    for group in gs:
        buf=[]
        for r in group:
            if len(r.s)<=64:buf.append(r)
            else:
                if len(buf)>=3:chunks.append(buf)
                buf=[]
        if len(buf)>=3:chunks.append(buf)
    check(b,chunks,'pad')
def unpack(x):
    return ((x[:,None]>>np.arange(9,-1,-1))&1)
def train(mode):
    x,w,g,i,f=setup(books['ZL'],mode)
    x=np.array(x)
    a=i[f[i]%3!=0]
    # Walsh-Hadamard transform of signed target counts.
    t=np.zeros((1024,10),int)
    np.add.at(t,x[a],1-2*unpack(x[a+1]))
    base=t.sum(0)<0
    for j in range(10):
        v=t.reshape(-1,2,1<<j,10)
        l,r=v[:,0].copy(),v[:,1].copy()
        v[:,0],v[:,1]=l+r,l-r
    k=np.abs(t).argmax(0)
    intercept=t[k,np.arange(10)]<0
    pred=((unpack(np.arange(1024))@unpack(k).T)%2)^intercept
    acc=(pred[x[a]]==unpack(x[a+1])).mean(0)
    assert np.allclose(acc,.5+abs(t[k,np.arange(10)])/(2*len(a)))
    for j in range(10):models.writerow([mode,j+1,int(intercept[j]),f'{k[j]:010b}',acc[j]])
    return pred,base,acc.mean()
stored={}
for mode in ['L10','R10','fold']:
    pred,base,acc=train(mode)
    stored[mode]=pred
    for b,gs in books.items():
        x,w,g,i,f=setup([a for a in gs if fol(a[0])%3==0],mode)
        x=np.array(x)
        def compare(a,c):
            y=unpack(x[c])
            return (base==y),(pred[x[a]]==y)
        u,v=compare(i,i+1)
        gain=v.mean(1)-u.mean(1)
        ids=np.unique(f[i])
        s=np.array([[gain[f[i]==h].sum(),(f[i]==h).sum()] for h in ids])
        bs=s[rng.integers(len(s),size=(5000,len(s)))].sum(1)
        ci=np.percentile(bs[:,0]/bs[:,1],[2.5,97.5])
        null=[]
        for j in range(999):
            order=np.argsort(g+rng.random(len(g)))
            h,l=compare(order[i],order[i+1])
            null.append(l.mean()-h.mean())
        p=(1+sum(np.array(null)>=gain.mean()-1e-12))/1000
        row=[b,mode,len(i),acc,u.mean(),v.mean(),u.all(1).mean(),v.all(1).mean(),*ci,np.mean(null),p]
        scores.writerow(row)
        print(b,mode,len(i),np.round(row[3:],5))
comparefile=table('exact.tsv','book mode modal matrix conditional valid_outputs')
for mode in ['L10','R10','fold']:
    x,w,g,i,f=setup(books['ZL'],mode)
    x=np.array(x)
    a=i[f[i]%3!=0]
    c=np.zeros((1024,1024),int)
    np.add.at(c,(x[a],x[a+1]),1)
    freq=c.sum(0)/len(a)
    conditional=(c+32*freq).argmax(1)
    for book,gs in books.items():
        x,w,g,i,f=setup([a for a in gs if fol(a[0])%3==0],mode)
        x=np.array(x)
        y=x[i+1]
        estimate=stored[mode][x[i]]@(2**np.arange(9,-1,-1))
        valid=np.mean(np.isin(estimate//32,np.arange(2,21)) & np.isin(estimate%32,[0,*range(2,21)])) if mode=='L10' else '-'
        comparefile.writerow([book,mode,np.mean(y==freq.argmax()),np.mean(y==estimate),np.mean(y==conditional[x[i]]),valid])
