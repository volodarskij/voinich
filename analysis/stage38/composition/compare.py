"""Python 3 + numpy. Run from anywhere. See PLAN.md and README.md."""
import os, sys
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = '1'
sys.dont_write_bytecode=True
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from source import read, fol, write

SEED=380173
CHANNELS=("short","extra","long","residual","all","unweighted","far")
def groups(book='ZL',join=False,relax=False):
    leaves=defaultdict(list)
    for r in read(book,join):
        if r.kind.startswith("P") and r.q in set("ABCDEFGMT"):
            leaves[r.p[:-1]].append(r)
    subset=defaultdict(lambda:defaultdict(dict))
    for key,rows in leaves.items():
        meta={(r.q,r.lang,r.hand) for r in rows if not relax or r.hand!='-'}
        bif={(fol(r.p) or {}).get('bifolio') for r in rows}
        if len(meta)!=1 or len(bif)!=1 or None in bif:continue
        if not relax and len({r.p for r in rows})!=2:continue
        q,l,h=meta.pop()
        if '-' in (h,l): continue
        subset[q+h+l][bif.pop()][key]=Counter(w for r in rows for w in r.words if w)
    for group,bb in sorted(subset.items()):
        complete=[(b,k,v) for b,d in sorted(bb.items()) if len(d)==2 for k,v in d.items()]
        if len(complete)>=4:yield Group(group,complete)

def spans(s,n):
    return set(s[i:i+n] for i in range(len(s)-n+1))

def features(words,counts,ns,min_tokens,min_types):
    terms=defaultdict(list)
    for i,w in enumerate(words):
        for n in ns:
            for term in sorted(spans('^'+w+'$',n)):
                terms[term].append(i)
    keep=[ix for ix in terms.values() if len(ix)>=min_types and counts[ix].sum()>=min_tokens]
    a=np.zeros((len(words),len(keep)))
    for col,ix in enumerate(keep):a[ix,col]=1
    return a

def basis(a):
    u,s,vt=np.linalg.svd(a,full_matrices=False)
    return u[:,s>s[0]*1e-9]

def far_matrix(words,short):
    # Delete identical, same internal 3-gram, and <=1 insertion/deletion/replacement.
    kernel=short@short.T
    np.fill_diagonal(kernel,0)
    lookup={w:i for i,w in enumerate(words)}
    near=defaultdict(list)
    for i,w in enumerate(words):
        for tri in spans(w,3):near[tri].append(i)
        for j in range(len(w)):
            near[w[:j]+'?'+w[j+1:]].append(i)
            k=lookup.get(w[:j]+w[j+1:])
            if k is not None:kernel[i,k]=kernel[k,i]=0
    for ix in near.values():
        if len(ix)>1:kernel[np.ix_(ix,ix)]=0
    return kernel

def ucenter(z):
    n=z.shape[-1]
    d=np.arange(n)
    z=z.copy()
    z[:,d,d]=0
    s=z.sum(2)/(n-2)
    z-=s[:,:,None]+s[:,None,:]-s.sum(1)[:,None,None]/(n-1)
    z[:,d,d]=0
    assert np.abs(z.sum(2)).max()<1e-8
    return z

def allmates(idx):
    if not idx:
        yield {}
        return
    i=idx[0]
    for j in idx[1:]:
        for d in allmates([k for k in idx if k not in (i,j)]):
            yield {**d,i:j,j:i}

def outrank(z):
    # Tolerance protects algebraic ties.
    n=z.shape[-1]
    u=z.copy()
    u[:,np.arange(n),np.arange(n)]=np.nan
    diff=u[:,:,:,None]-u[:,:,None,:]
    tol=np.max(abs(z),axis=(1,2))[:,None,None,None]*1e-10
    auc=((diff>tol).sum(-1)+.5*((np.abs(diff)<=tol).sum(-1)-1))/(n-2)
    np.put_along_axis(auc,np.arange(n)[None,:,None],0.,axis=-1)
    return auc

class Group:
    def __init__(self,name,complete):
        self.name=name
        self.block=name[0] if name[0] in 'MT' else 'A-G'
        self.info=[(b,k) for b,k,v in complete]
        self.n=n=len(complete)
        self.mate=np.arange(n)^1
        self.words=sorted(set().union(*(set(v) for b,k,v in complete)))
        self.c=c=np.array([[v[w] for w in self.words] for b,k,v in complete])
        self.v=v=c.sum(0)
        self.length=c.sum(1)
        self.pool=np.repeat(np.arange(len(v)),v)
        self.p=v/v.sum()
        s=features(self.words,v,[2],10,5)
        t=features(self.words,v,[3,4],4,2)
        root=np.sqrt(self.p)[:,None]
        self.short=basis(root*np.column_stack([np.ones(len(v)),s]))
        a=root*t
        self.long=basis(a-self.short@(self.short.T@a))
        assert np.max(np.abs(self.short.T@self.long))<1e-7
        self.far=far_matrix(self.words,self.short)
        self.maps=np.array([[m[i] for i in range(n)] for m in allmates(list(range(n)))])
        assert np.array_equal(self.maps[0],self.mate)
        self.repeat=np.repeat(np.arange(len(v)),np.where(v<=.01*v.sum(),v//2,0))

    def score(self,c=None):
        c=self.c if c is None else c
        assert np.array_equal(c.sum(0),self.v) and np.array_equal(c.sum(1),self.length)
        f=c/self.length[:,None]-self.p
        x=f/np.sqrt(self.p)
        y=x@self.short
        z=x@self.long
        a,b,h=y@y.T,z@z.T,x@x.T
        r=np.array([a,h-a,b,h-a-b,h,f@f.T,(x@self.far)@x.T])
        return ucenter(r)

    def evaluate(self,s):
        # Return sums over queries for every possible perfect matching.
        return s[:,np.arange(self.n),self.maps].sum(-1)

    def artificial(self,mode,dose,rng):
        if mode=='short':
            y=self.short@rng.standard_normal(self.short.shape[1])/np.sqrt(self.p)
            y=(y-np.dot(y,self.p))/np.std(y[self.pool])
            label=np.repeat(rng.permutation(self.n//2)<self.n//4,2)
            part=np.argsort(dose*y[self.pool]+rng.standard_normal(len(self.pool)))
            k=self.length[label].sum()
            order=np.r_[np.where(label)[0],np.where(~label)[0]]
            take=np.r_[rng.permutation(self.pool[part[:k]]),rng.permutation(self.pool[part[k:]])]
            counts=np.zeros_like(self.c)
        else:
            reps=np.rint(np.minimum(self.length[::2],self.length[1::2])*dose).astype(int)
            m=int(reps.sum())
            if mode=='same':
                chosen=rng.choice(self.repeat,m,replace=False)
                pairs=np.column_stack((chosen,chosen))
            elif mode=='core':
                pairs=self.sample_core(m,rng)
            else:raise ValueError(mode)
            counts=np.zeros_like(self.c)
            i=np.repeat(np.arange(self.n//2)*2,reps)
            np.add.at(counts,(i,pairs[:,0]),1)
            np.add.at(counts,(i+1,pairs[:,1]),1)
            take=np.repeat(np.arange(len(self.v)),self.v-counts.sum(0))
            rng.shuffle(take)
            order=np.arange(self.n)
        j=0
        for i in order:
            k=j+self.length[i]-counts[i].sum()
            counts[i]+=np.bincount(take[j:k],minlength=len(self.v))
            j=k
        return counts

    def sample_core(self,m,rng):
        # Draw two different forms carrying an identical internal 4-gram.
        if not hasattr(self,'cores'):
            d=defaultdict(list)
            for i,w in enumerate(self.words):
                if self.p[i]>.01:continue
                for tri in sorted(spans(w,4)):d[tri].append(i)
            self.cores=[ix for ix in d.values() if len(ix)>=2]
        left=self.v.copy()
        out=[]
        while len(out)<m:
            prev=len(out)
            for j in rng.permutation(len(self.cores)):
                a=[i for i in self.cores[j] if left[i]]
                if len(a)<2:continue
                pair=rng.choice(a,2,replace=False)
                left[pair]-=1
                out.append(pair)
                if len(out)==m:break
            if len(out)==prev:raise ValueError((self.name,m,prev))
        return np.array(out,dtype=int).reshape((-1,2))

def combined(gg,rows,rng,draws):
    tot=np.zeros((rows[0].shape[0],draws+1))
    for g,t in zip(gg,rows):
        tot+=t[:,np.r_[0,rng.integers(t.shape[1],size=draws)]]
    return tot/sum(g.n for g in gg)

def test(t):
    return ((t[:,1:]>=t[:,0,None]-1e-12).sum(-1)+1)/t.shape[1]

def result(run,gg,details,manifest):
    rng=np.random.default_rng(SEED)
    raw=[g.score() for g in gg]
    out=[]
    for g,z in zip(gg,raw):
        u=outrank(z)
        for i,(b,k) in enumerate(g.info):
            manifest.append(dict(run=run,group=g.name,bifolio=b,f=k,length=g.length[i],
                  types=len(g.words),short_df=g.short.shape[1]-1,long_df=g.long.shape[1],
                  residual_df=len(g.words)-g.short.shape[1]-g.long.shape[1]))
            for j,(_,l) in enumerate(g.info):
                if i!=j:
                    details.append(dict(run=run,group=g.name,query=k,candidate=l,correct=int(j==g.mate[i]),
                       **dict(zip(CHANNELS,z[:,i,j])),**dict(zip(('auc_'+a for a in CHANNELS),u[:,i,j]))))
    for subset in ('all','A-G','M','T'):
        keep=[(g,z) for g,z in zip(gg,raw) if subset=='all' or g.block==subset]
        sel=[g for g,z in keep]
        a=combined(sel,[g.evaluate(outrank(z)) for g,z in keep],rng,99999)
        m=combined(sel,[g.evaluate(z) for g,z in keep],rng,99999)
        # Top-1 with fractional ties.
        top=np.zeros(len(CHANNELS))
        for g,z in keep:
            za=z.copy()
            za[:,np.arange(g.n),np.arange(g.n)]=-np.inf
            win=np.isclose(za,za.max(2,keepdims=True),rtol=1e-10,atol=1e-13)
            top+=g.evaluate(win/win.sum(2,keepdims=True))[:,0]
        n=sum(g.n for g in sel)
        for i,name in enumerate(CHANNELS):
            out.append(dict(run=run,subset=subset,n=n,channel=name,auc=a[i,0],
                p=test(a)[i],mean_pair=m[i,0],p_mean=test(m)[i],top=top[i]/n,
                chance_top=sum(g.n/(g.n-1) for g in sel)/n))
    return out

def calibrate(gg,reps=250):
    rng=np.random.default_rng(SEED+9)
    out=[]
    for mode,levels in [('same',[0,.01,.025,.05]),('core',[.025,.05]),('short',[.2,.4])]:
        for dose in levels:
            values=[]
            ps=[]
            for _ in range(reps):
                t=combined(gg,[g.evaluate(outrank(g.score(g.artificial(mode,dose,rng)))) for g in gg],rng,999)
                values.append(t[:,0])
                ps.append(test(t))
            v=np.asarray(values)
            power=(np.asarray(ps)<=.05).mean(0)
            for j,ch in enumerate(CHANNELS):
                out.append(dict(mode=mode,dose=dose,trials=reps,channel=ch,auc=v[:,j].mean(),
                    auc05=np.quantile(v[:,j],.05),auc95=np.quantile(v[:,j],.95),power05=power[j]))
            print('control',mode,dose,np.round(v.mean(0),3),np.round(power,2),flush=True)
    return out

def main():
    manifest,details,res=[],[],[]
    for name,args in [('ZL',()),('IT',('IT',)),('joined',('ZL',True)),('relaxed',('ZL',False,True))]:
        gg=list(groups(*args))
        if name=='ZL':primary=gg
        res+=result(name,gg,details,manifest)
    write(D/'leaves.tsv',manifest)
    write(D/'scores.tsv',details)
    write(D/'results.tsv',res)
    for r in res:
        if r['run']=='ZL':
            print(r['subset'],r['channel'],*(round(r[k],5) for k in ('auc','p','mean_pair','p_mean','top')),flush=True)
    write(D/'calibration.tsv',calibrate(primary))

if __name__=='__main__':main()
