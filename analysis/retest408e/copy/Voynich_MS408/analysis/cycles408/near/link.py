"""Does the approximate shared bearing of okal predict anything else?"""
from geometry67 import *
from pairing import distance,subs
from location import heads
from functools import lru_cache
from collections import Counter
FIELD='cover lcs4 length similarity exact_word'.split()
A=[0,4,5,6,7,10]
PRED=[(2+d*(np.arange(12)-2))%12 for d in (1,-1)]
ARMS=np.r_[np.arange(1,7),np.arange(9,15)]
@lru_cache(None)
def compare(a,b):
    # A and B have their apparent spaces. Breaks between different lines are
    # never joined here. Reading ambiguities are neither letters nor wildcards.
    x=flat(a);y=flat(b)
    common=subs(x)&subs(y)
    best=max(map(len,common),default=0)
    near=sorted(s for s in common if len(s)==best)
    vals=[int('?' not in x and x in y),int(best>=4),best,1-distance(x,y)/max(len(x),len(y)),int('?' not in x and x in b.split('.'))]
    return np.array(vals),near
def labels(ed):
    book=data(ed)
    cap=[book[f'f67r2.{k}'][2] if k else '' for k in heads]
    arr={
        'edge':[book['f67v1.'+str(k)][2] for k in range(1,13)],
        'caption':[book['f67r1.'+str(k)][2] for k in range(8,20)],
        'rays':[book['f67v1.'+str(k)][2] for k in range(13,30)]}
    arr['behind']=[arr['rays'][k] for k in ARMS]
    return cap,arr
def angles():
    g={k:(c,m) for k,mode,c,m in geometries() if mode=='ellipse0'}
    th=lambda z,p:degrees(float(z['x']),float(z['y']),g[p])[0]
    base=np.array([th(z,'right') for z in rows('faces')])
    for z in rows('loci'):
        if z['class']=='between':base[int(z['view'])-1]=th(z,'right')
    targets={n:np.array([th(z,('R' if k=='caption' else 'V')) for z in rr('loci') if z['kind']==k])
             for n,k in [('caption','caption'),('edge','edge'),('rays','ray')]}
    targets['behind']=targets['rays'][ARMS]
    # The word anchor within the edge caption is not the centre of the frame.
    first=th(next(z for z in rr('pointers') if z['locus']=='f67v1.3' and z['group']=='1'),'V')
    return base,targets,first
def options():
    base,targets,first=angles()
    detail=[]
    for typ,seq in targets.items():
        seen=[]
        for d in (1,-1):
            t=(first+d*(base-base[2]))%360
            arr=wrap(seq[None,:]-t[:,None])
            j=np.abs(arr).argmin(1)
            for i,k in enumerate(j):
                detail.append([typ,d,i+1,base[i],t[i],k+1,seq[k],arr[i,k],round(abs(arr[i,k]),4)])
            seen.append(j)
        yield typ,seen
    tbl('links_angle','target direction i base mapped j candidate delta distance',detail)
def trial(cap,dst):
    obs=np.zeros((12,len(dst),len(FIELD)))
    for i,w in enumerate(cap):
        if not w:continue
        for j,o in enumerate(dst):obs[i,j]=compare(w,o)[0]
    return obs
def evaluation():
    results=[];per=[];links=[];store=[]
    opts=dict(options())
    inc=np.arange(12)
    R=np.random.default_rng(6767)
    rest=np.delete(inc,2)
    ji=rest[np.argsort(R.random((49999,len(rest))),1)]
    perm=np.insert(ji,2,2,axis=1)
    assert np.all(perm[:,2]==2)
    for ed in ('ZL','IT'):
        cap,fields=labels(ed)
        for tag,y in fields.items():
            val=trial(cap,y)
            for i,t in enumerate(cap):
                if not t:continue
                for j,u in enumerate(y):
                    m,z=compare(t,u)
                    per.append([ed,tag,i+1,j+1,t,u,*m,' '.join(z)])
            for mode,order in [('ordinal',PRED),('angle',opts[tag])]:
                if tag=='rays' and mode=='ordinal':continue
                for d,query in zip((1,-1),order):
                    if tag in ('edge','behind'):assert query[2]==2
                    primary=val[A,query[A]].sum(0)
                    g=len(y)
                    alternatives=np.stack([val[A,(a+b*query[A])%g].sum(0) for a,b in itertools.product(range(g),(1,-1))])
                    rank=(alternatives>=primary-1.e-10).sum(0)
                    altmean=alternatives.mean(0)
                    controls=val[inc[A],perm[:,query[A]]].sum(1) if g==12 else None
                    for k,f in enumerate(FIELD):
                        if controls is None:pm=pn=''
                        else:pm=(controls[:,k]>=primary[k]-1e-10).sum()+1;pn=len(controls)+1
                        results.append([ed,tag,mode,d,f,primary[k],altmean[k],rank[k],len(alternatives),pm,pn,alternatives[:,k].max()])
                    for i,t in enumerate(cap):
                        if not t:continue
                        j=query[i];u=y[j];m,z=compare(t,u)
                        links.append([ed,tag,mode,d,i+1,j+1,int(i==2),t,u,*m,' '.join(z)])
                    if ed=='ZL' and tag in ('edge','behind'):
                        print(tag,mode,d,primary.round(3),rank)
        # artificial copies made using this exact assignment.
        for damaged in (0,1,2):
            o=fields['edge'][:]
            for i in A:
                s=flat(cap[i])
                s=s[:2]+('x'*damaged)+s[2+damaged:]
                o[i]=s+'.ary'
            val=trial(cap,o)
            opt=np.stack([val[A,(q+d*np.array(A))%12].sum(0) for q,d in itertools.product(inc,(1,-1))])
            for k,tag in enumerate(FIELD):
                store.append([ed,damaged,tag,opt[0,k],sum(opt[:,k]>=opt[0,k]-1e-9),len(opt)])
    h=' '.join(FIELD)+' common'
    tbl('measure','edition set i j name target '+h,per)
    tbl('correspondence','edition set mode direction i j seed name target '+h,links)
    tbl('link_results','edition set mode direction metric observed baseline ge n perm_ge samples best',results)
    tbl('link_control','edition edits metric observed ge n',store)
def extended():
    misc=[];allsets=[];by=[]
    for ed in ('ZL','IT'):
        cap,fields=labels(ed)
        book=data(ed)
        # No splitting the source into hand-picked pieces.
        for typ in ['red','body','between','face']:
            sources=[(int(z['view']),int(z['number']),book['f67r2.'+z['number']][2]) for z in rows('loci') if z['class']==typ]
            for tag in ['edge','caption','behind']:
                plate=np.zeros((12,12,len(FIELD)))
                for i,k,t in sources:
                    for m,u in enumerate(fields[tag]):
                        z,s=compare(t,u)
                        plate[i-1,m]+=z
                        if z[0] or z[1]:misc.append([ed,typ,tag,i,k,m+1,t,u,*z,' '.join(s)])
                count=[]
                for b in range(12):
                    for d in (1,-1):
                        ix=np.arange(12);a=(b+d*(ix-2))%12
                        z=plate[ix,a].sum(0)
                        count.append(z)
                        allsets.append([ed,typ,tag,b+1,d,*z])
                best=np.array(count).max(0)
                for k,f in enumerate(FIELD):by.append([ed,typ,tag,f,best[k],count[4][k],count[5][k],sum(c[k]>=best[k] for c in count)])
    h=' '.join(FIELD)
    tbl('fragments','edition row target i number j name text '+h+' common',misc)
    tbl('link_look','edition row target at_3 direction '+h,allsets)
    tbl('link_scan','edition row target metric best direct mirror tied',by)
if __name__=='__main__':evaluation();extended()

