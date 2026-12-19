from pathlib import Path
import numpy as np,sys,csv,re
from collections import Counter,defaultdict
from group import automorphisms
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage52'))
from info import corpus
abc=' _oeaydiklrtnqshcpfmg'
hands='12345'
rng=np.random.default_rng(530)
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def get(book):
    d=defaultdict(lambda:np.zeros((33,33)))
    for r,words in corpus(book)[0]:
        if r.hand not in hands:continue
        f=int(re.search(r'\d+',r.p)[0]) if r.p!='fRos' else 85
        for word in words:
            a=[32]+[abc.index(c) for c in word]+[32]
            for i,j in zip(a,a[1:]):d[r.hand,f,r.lang+r.ill][i,j]+=1
    return d
books={b:get(b) for b in ['ZL','IT']}
zl=books['ZL']
# Greedy balance by the fraction of each hand's word count. Never split a leaf.
mass=defaultdict(lambda:np.zeros(5))
for (h,f,s),v in zl.items():mass[f][int(h)-1]+=v[32].sum()
total=sum(mass.values())
fold={};load=np.zeros((3,5))
for f in sorted(mass,key=lambda f:-max(mass[f]/total)):
    w=mass[f]/total
    j=np.argmin(load@w)
    fold[f]=int(j);load[j]+=w
assert all(f in fold for d in books.values() for _,f,_ in d)
foldfile=table('folds.tsv','folio fold H1 H2 H3 H4 H5')
for f in sorted(fold):foldfile.writerow([f,fold[f],*map(int,mass[f])])
print('fractions',load)
I=np.arange(33)
G=np.column_stack([automorphisms(),np.full(64,32)])
X=np.array([np.r_[np.arange(32)^i,32] for i in range(32)])
assert len(G)==64
for p in G:
    assert np.array_equal(p[np.arange(32)[:,None]^np.arange(32)],p[:32,None]^p[:32])
    assert sorted(p[2:21])==list(range(2,21))
def cost(v):
    # 32 potential 5-bit values plus a distinct end-of-word symbol
    return -np.log2((v+.5)/(v.sum(1,keepdims=True)+16.5))
def loss(a,c,p):
    return (a*c[p[:,None],p]).sum()
swaps=np.array([(i,j) for i in range(2,21) for j in range(i+1,21)])
def best(a,c,P):
    i,j=np.nonzero(a)
    val=(c[P[:,i],P[:,j]]*a[i,j]).sum(1)
    return P[val.argmin()].copy()
def fit(a,c):
    out={'same':I,'xor':best(a,c,X),'gf':best(a,c,G)}
    winner=I.copy();low=loss(a,c,winner)
    for start in range(10):
        p=I.copy()
        if start==1:p=out['gf'].copy()
        if start>=2:rng.shuffle(p[2:21])
        while True:
            P=np.tile(p,(len(swaps)+1,1))
            idx=np.arange(1,len(P))
            i,j=swaps.T
            P[idx,i],P[idx,j]=p[j],p[i]
            q=best(a,c,P)
            if loss(a,c,q)>=loss(a,c,p)-1e-8:break
            p=q
        if loss(a,c,p)<low-1e-8:winner=p;low=loss(a,c,p)
    out['perm']=winner
    return out
maps=table('maps.tsv','scope hand fold model train_words ref_words train_gain changed key substitutions')
detail=table('detail.tsv','scope hand fold book folio stratum model words N bits base')
results=defaultdict(lambda:defaultdict(lambda:np.zeros(4)))
for scope in ['all','BH','BT','BC']:
    for h in hands:
        for j in range(3):
            def aggregate(own):
                return sum((v for (k,f,s),v in zl.items() if (h==k)==own and fold[f]!=j and scope in ('all',s)),np.zeros((33,33)))
            a,ref=aggregate(True),aggregate(False)
            if not a.sum() or not ref.sum():continue
            c=cost(ref)
            models=fit(a,c)
            models['own']=I
            for name,p in models.items():
                target=cost(a) if name=='own' else c
                sub=','.join(abc[i]+'>'+abc[p[i]] if p[i]<21 else abc[i]+'>'+str(p[i]) for i in range(2,21) if p[i]!=i)
                maps.writerow([scope,h,j,name,int(a[32].sum()),int(ref[32].sum()),(loss(a,c,I)-loss(a,target,p))/a.sum(),sum(p[2:21]!=I[2:21]),','.join(map(str,p[:32])),sub or '-'])
                for b,d in books.items():
                    for (k,f,s),v in d.items():
                        if k!=h or fold[f]!=j or scope not in ('all',s):continue
                        l,base=loss(v,target,p),loss(v,c,I)
                        detail.writerow([scope,h,j,b,f,s,name,int(v[32].sum()),int(v.sum()),l,base])
                        for tag in [h,'pool']:
                            results[scope,b,tag,name][f]+=[v[32].sum(),v.sum(),l,base]
out=table('scores.tsv','scope book hand model folios words N loss gain lo hi')
for key,by in sorted(results.items()):
    x=np.array(list(by.values()))
    w,n,l,b=x.sum(0)
    bs=x[rng.integers(len(x),size=(5000,len(x)))].sum(1)
    ci=np.percentile((bs[:,3]-bs[:,2])/bs[:,1],[2.5,97.5])
    out.writerow([*key,len(x),int(w),int(n),l/n,(b-l)/n,*ci])
    if key[2]=='pool' or (key[:2]==('all','ZL') and key[-1]=='perm'):print(*key,len(x),int(w),*np.round([l/n,(b-l)/n,*ci],5))
