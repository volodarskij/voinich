from modelprobe import *
def dataset(public=False):
    pages=read('toy.jsonl')
    if public:
        pages=read('../public/challenge.jsonl')+read('../public/negative.jsonl')+pages
    return pages
def events(y,ix,p):
    r=np.arange(len(y))
    bos=np.r_[0,np.nonzero(y==EOS)[0][:-1]+1]
    end=np.flatnonzero(y==EOS)
    z=p[r,y]
    rank=(p>z[:,None]).sum(1)
    cost=-np.log2(z)
    info=-np.log2(np.maximum(p,1e-35))
    h=(p*info).sum(1)
    cdf=(p.cumsum(1)[r,y]-.5*z)
    q=np.sort(p,1)[:,::-1]
    cdfRank=q.cumsum(1)[r,rank]-.5*z
    def add(x): return np.add.reduceat(x,bos,axis=0)
    def interval(cdf):
        e=cost.cumsum()
        low=add((cdf-.5*z)*2**(cost-e+(e-cost)[bos][ix]))
        return low+.5*2**(-add(cost))
    def mx(x): return np.maximum.reduceat(x,bos)
    def prior(x):return np.r_[False,x[:-1]]
    letters=np.array(list(ABC+' '))
    wlen=end-bos
    cnt=add(eye[y])
    resid=eye[y]-p
    pred=add(p)
    median=(cdf>.5).astype(int)
    clean=(np.abs(cdf-.5)>.5*z)
    kt=np.isin(y,[ABC.index('k'),ABC.index('t')])
    freqs={}
    seen=np.zeros(len(bos))
    chars=letters[y]
    for j,w in enumerate(''.join(chars).split()):
        seen[j]=j-freqs.get(w,j)
        freqs[w]=j
    allw=dict(length=wlen,odd=wlen%2,long=wlen>=5,mod3=wlen%3,one=wlen==1,initial=y[bos],final=y[end-1],sumbits=add(cost),delta=add(cost-h),maxbits=mx(cost),firstbits=cost[bos],endbits=cost[end],lastbits=cost[end-1],entropy=add(h),maxrank=mx(rank),rank=add(rank),firstrank=rank[bos],firsttop=rank[bos]==0,topHits=add((rank==0)-q[:,0]),firstcdf=cdf[bos],firstcdfRank=cdfRank[bos],wordcdf=interval(cdf),wordrankcdf=interval(cdfRank),repeat=seen>0,near=(seen>0)&(seen<12),popular=mx(q[:,0]-z),sumcodes=(add(y)-EOS)%2,initialodd=y[bos]%2,finalodd=y[end-1]%2)
    for k,j in enumerate(ABC):
        allw['n'+j]=cnt[:,k]
        allw['d'+j]=cnt[:,k]-pred[:,k]
        allw['f'+j]=chars[bos]==j
        allw['e'+j]=chars[end-1]==j
        allw['b'+j]=resid[bos,k]
    for k in ['kt','pf','oyq','cs','oaeiy','lr','oy','ktpf','aeio']:
        ii=np.array([ABC.index(i) for i in k])
        allw['n'+k]=cnt[:,ii].sum(1)
        allw['f'+k]=np.isin(y[bos],ii)
        allw['e'+k]=np.isin(y[end-1],ii)
    alle=dict(rank=rank,head=rank==0,rank1=rank==1,rare=rank>=4,letter=y,first=y%2,cost=cost,delta=cost-h,entropy=h,topdiff=(rank==0)-q[:,0],top2diff=(rank<2)-q[:,:2].sum(1),cdf=cdf,rankcdf=cdfRank,median=median,clean=clean,conf=q[:,0],runner=q[:,1],low=(z<.01),high=(z>.8))
    return np.array(list(allw.values()),float),list(allw),np.array(list(alle.values()),float),list(alle)
def build(public=False):
    pages=dataset(public)
    if public:pages=pages[:416]
    W=[]; E=[]
    for j in range(0,len(pages),64):
        for rec in predict(pages[j:j+64]):
            w,wn,e,en=events(*rec)
            W.append(w.astype('f'))
            E.append(e[:,:1300].astype('f'))
        print(j,flush=True)
    n=min(len(e[0]) for e in E)
    np.savez('observed.npz' if public else 'toy.npz',W=W,wn=wn,E=[e[:,:n] for e in E],en=en,lang=[p['lang'] for p in pages])
def data(public=False):
    x=[np.load(f+'.npz') for f in (['observed','toy'] if public else ['toy'])]
    n=min(v['E'].shape[-1] for v in x)
    return np.concatenate([v['W'] for v in x]),list(x[0]['wn']),np.concatenate([v['E'][:,:,:n] for v in x]),list(x[0]['en']),np.concatenate([v['lang'] for v in x])
if __name__=='__main__':build('public' in sys.argv)
