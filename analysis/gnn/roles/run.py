"""Role classes from model forecasts. No use of T for the partition or alignment."""
from collections import Counter
from pathlib import Path
from itertools import permutations, combinations
import numpy as np
import csv
import re

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'experts' / 'data'
OUT = HERE.parent / 'out'
NODES = HERE.parents[1] / 'lingraph' / 'out' / 'nodes.tsv'
ED = ['ZL','IT']
SCALES = [4,6,8]
K = 6
SHUFFLES = 4999
SEED = 612317
PERMS = np.array(list(permutations(range(K))))

def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))

def write(stem, rows):
    with (HERE/(stem+'.tsv')).open('w', encoding='utf8', newline='') as f:
        t = csv.DictWriter(f, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
        t.writeheader()
        t.writerows(rows)

def profiles(mean):
    m = np.asarray(mean,dtype=float)
    assert np.isfinite(m).all() and (m>=0).all() and np.allclose(m.sum(1), 1, atol=1e-5)
    right = m/m.sum(1,keepdims=True)
    assert right.sum(0).min()>0
    left = right.T/right.T.sum(1,keepdims=True)
    def half(p):
        x = p**.5
        x -= x.mean(0)
        return x/(np.mean(np.sum(x*x,axis=1))**.5)
    return np.column_stack([half(left), half(right)]),left,right

def ward(x, scales=SCALES):
    """Keep row and column i when merging i < j. Distances are increments in SSE."""
    n=len(x)
    xx=np.sum(x*x,axis=1)
    d=np.maximum(.5*(xx[:,None]+xx[None,:])-x@x.T, 0)
    d=np.triu(d,1)+np.tril(np.full_like(d,np.inf))
    sizes=np.ones(n,dtype=int)
    labels=np.arange(n)
    partitions={}
    for count in range(n-1,min(scales)-1,-1):
        i,j=np.unravel_index(d.argmin(), d.shape)
        assert i<j and np.isfinite(d[i,j])
        c=np.flatnonzero((sizes>0)&(np.arange(n)!=i)&(np.arange(n)!=j))
        a,b,h=sizes[i],sizes[j],sizes[c]
        di=d[np.minimum(i,c),np.maximum(i,c)]
        dj=d[np.minimum(j,c),np.maximum(j,c)]
        new=((h+a)*di+(h+b)*dj-h*d[i,j])/(h+a+b)
        d[np.minimum(i,c),np.maximum(i,c)]=np.maximum(new,0.)
        d[j,:]=np.inf;d[:,j]=np.inf
        labels[labels==j]=i
        sizes[i]+=sizes[j];sizes[j]=0
        if count in scales:
            partitions[count]=np.unique(labels,return_inverse=True)[1]
    return partitions

def matching(y, ref):
    counts=np.bincount(K*y+ref,minlength=K**2).reshape(K,K)
    best=counts[np.arange(K),PERMS].sum(1).argmax()
    return PERMS[best][y]

def ari(a,b):
    comb2=lambda v: np.sum(v*(v-1)/2)
    x,y=comb2(np.bincount(a)),comb2(np.bincount(b))
    z=comb2(np.bincount(a*(b.max()+1)+b))
    expected=x*y/(len(a)*(len(a)-1)/2)
    denom=(x+y)/2-expected
    return (z-expected)/denom if denom>0 else 1.

def label_order(y,x):
    distance=np.zeros(len(y))
    examples=[]
    for i in range(K):
        ix=np.flatnonzero(y==i)
        distance[ix]=np.linalg.norm(x[ix]-x[ix].mean(0),axis=1)
        examples.append(ix[distance[ix].argmin()])
    return np.argsort(np.argsort(examples))[y],distance

def partition(stack,kind,word):
    means=stack.mean(1)
    x,left,right=profiles(means.mean(0))
    single=[[ward(profiles(p)[0]) for p in bank] for bank in stack]
    readout=[ward(profiles(p)[0]) for p in means]
    consensus=ward(x)
    stability=[]
    for n in SCALES:
        values=[[ari(i[n],j[n]) for i,j in combinations(bank,2)] for bank in single]
        stability.append(dict(model=kind,k=n,starts_ZL=np.mean(values[0]),starts_IT=np.mean(values[1]),
                              min_start=min(map(min,values)),cross=ari(readout[0][n],readout[1][n]),
                              zl_joint=ari(readout[0][n],consensus[n]),it_joint=ari(readout[1][n],consensus[n]),
                              smallest=min(np.bincount(consensus[n])),largest=max(np.bincount(consensus[n]))))
    y,dist=label_order(consensus[K],x)
    consensus[K]=y
    labels=[matching(e[K],y) for e in readout]
    aligned=np.array([matching(e[K],y) for bank in single for e in bank])
    agree=(aligned==y).mean(0)
    nodes=[dict(word=w,group=y[i]+1,agreement=agree[i],zl=labels[0][i]+1,it=labels[1][i]+1,
                typicality=-dist[i]) for i,w in enumerate(word)]
    def words(ids):return ' '.join(word[i] for i in ids)
    groups=[]
    for j in range(K):
        ix=np.flatnonzero(y==j)
        def salient(p):
            change=p[ix].mean(0)-p.mean(0)
            return words([i for i in np.argsort(-change,kind='stable') if change[i]>0][:3])
        groups.append(dict(group=j+1,n=len(ix),examples=words(ix[np.argsort(dist[ix],kind='stable')[:5]]),
                          left=salient(left),right=salient(right),agreement=agree[ix].mean()))
    return consensus,stability,nodes,groups

def observed(ed,part,word):
    index={w:i for i,w in enumerate(word)}
    a=[];b=[];leaf=[]
    for r in read(DATA/f'{ed}_{part}_gold.tsv'):
        ws=r['words'].split()
        for u,v in zip(ws,ws[1:]):
            if u in index and v in index:
                a.append(index[u]);b.append(index[v])
                leaf.append(re.match(r'f\d+',r['id'])[0])
    return np.array(a),np.array(b),np.array(leaf)

def train_table(a,b,n,keep_prior=.5):
    m=np.bincount(b,minlength=n)+keep_prior
    return m/m.sum()

def gain(a,b,target,source_group,target_group):
    """Return log2 ratio of conditional prediction to base in class coordinates."""
    n=max(target_group)+1
    prior=np.bincount(target_group,weights=target)
    cnt=np.bincount(n*source_group[a]+target_group[b],minlength=n*(max(source_group)+1)).reshape(-1,n)
    q=(cnt+10*prior[None,:])/(10.+cnt.sum(1,keepdims=True))
    return np.log2(q/prior)

def shuffle_bank(word,draws=SHUFFLES):
    rng=np.random.default_rng(SEED)
    ends=np.array([w[0]+w[-1] for w in word])
    perm=np.tile(np.arange(len(word)),(draws,1))
    for k in sorted(set(ends)):
        ix=np.flatnonzero(ends==k)
        if len(ix)>1:
            perm[:,ix]=ix[np.argsort(rng.random((draws,len(ix))),axis=1)]
    return perm

def compare(word,ed,models,perms,training,held):
    a,b,train_leaf=training
    u,v,test_leaf=held
    assert not set(train_leaf)&set(test_leaf)
    prior=train_table(a,b,len(word))
    base=-np.log2(prior[v]).mean()
    leaves,lf=np.unique(test_leaf,return_inverse=True)
    rows=[];by_leaf=[];tallies=[]
    for kind,src,dst in models:
        obs=gain(a,b,prior,src,dst)
        values=obs[src[u],dst[v]]
        effect=values.mean()
        sums=np.bincount(lf,weights=values)
        den=np.bincount(lf)
        for i,k in enumerate(leaves):
            by_leaf.append(dict(ed=ed,method=kind,leaf=k,n=den[i],gain=sums[i]/den[i]))
        p=mean=lo=hi=diff=movable=''
        if kind=='full6':
            n=obs.shape[1]
            train_pairs=np.bincount(n*src[a]+dst[b],minlength=n*n)
            test_pairs=np.bincount(n*src[u]+dst[v],minlength=n*n)
            for i,j in np.ndindex(n,n):
                used=(src[u]==i)&(dst[v]==j)
                edges=Counter(word[t][-1]+word[z][0] for t,z in zip(u[used],v[used]))
                best=min(edges,key=lambda k:(-edges[k],k)) if edges else ''
                count=test_pairs[n*i+j]
                assert count==sum(edges.values())
                total=int((src[u]==i).sum())
                tallies.append(dict(ed=ed,left_group=i+1,right_group=j+1,train=train_pairs[n*i+j],
                                    test=count,log_lift=obs[i,j],test_source=total,
                                    share=count/total if total else '',base_share=(dst[v]==j).mean(),
                                    top_letters=best,top_count=edges[best]))
            sims=[]
            for idx in perms:
                q=src[idx]
                sb=gain(a,b,prior,q,q)
                sims.append(sb[q[u],q[v]].mean())
            sims=np.array(sims)
            movable=np.any(src[perms]!=src,axis=0).sum()
            mean=sims.mean()
            lo,hi=np.quantile(sims,[.025,.975])
            p=(1+np.sum(sims>=effect-1e-12))/(1+len(sims))
            diff=effect-mean
        rows.append(dict(ed=ed,method=kind,n=len(u),base=base,bits=base-effect,gain=effect,
                         wins=int((sums>0).sum()),movable=movable,null=mean,lo=lo,hi=hi,excess=diff,p=p))
    return rows,by_leaf,tallies

def run():
    word=[r['label'] for r in read(NODES)]
    assert len(word)==154 and word==sorted(set(word))
    data={}
    for ed in ED:
        with np.load(OUT/f'{ed}.npz',allow_pickle=False) as z:
            assert word==z['words'].tolist()
            data[ed]={key:z[key].astype(float) for key in ('full','plain')}
            assert all(p.shape==(5,len(word),len(word)) for p in data[ed].values())
    stability=[];scores=[];leaves=[];counts=[];models=[]
    for kind in ['full','plain']:
        stack=np.stack([data[e][kind] for e in ED])
        assignments,stats,nodes,groups=partition(stack,kind,word)
        stability+=stats
        for k in SCALES:
            models.append((kind+str(k),assignments[k],assignments[k]))
        if kind=='full':
            write('nodes',nodes)
            write('classes',groups)
    models.append(('last_first',np.unique([w[-1] for w in word],return_inverse=True)[1],
                    np.unique([w[0] for w in word],return_inverse=True)[1]))
    perms=shuffle_bank(word)
    for ed in ED:
        items=compare(word,ed,models,perms,observed(ed,'train',word),observed(ed,'test',word))
        newscore,newleaf,newcounts=items
        scores+=newscore;leaves+=newleaf;counts+=newcounts
    for name,rows in [('stability',stability),('scores',scores),('leaves',leaves),('transitions',counts)]:
        write(name,rows)

if __name__=='__main__':run()
