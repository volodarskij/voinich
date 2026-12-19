"""Half a correct placement for a tie. Every discordant pair has weight 1/n_group.
Paired differences are always marked minus plain. Draw at the group of conjugate
leaves (or a full quire). Tails do not account for exploratory choices.
"""
from lib import *

def pairs(rows,fields=['p','key'],label='bit'):
    d=defaultdict(lambda:[[],[]])
    for r in rows:
        try: d[tuple(r[f] for f in fields)][int(r[label])].append(r)
        except:print(r);raise
    for g,(neg,pos) in d.items():
        w=1/(len(neg)+len(pos))
        for a,b in itertools.product(pos,neg):yield a,b,w
def firstclass(pairs):
    return {r['id']:r for a,b,w in pairs for r in [a,b]}
def estimate(pairlist,delta,cluster='sheet',draws=5000,perm=9999,seed=2178):
    data=[];c=defaultdict(list);ids=set();pp=set();ll=set()
    for a,b,w in pairlist:
        di=delta(a,b)
        if di is None or not np.isfinite(di):continue
        assert a[cluster]==b[cluster],(cluster,a[cluster],b[cluster])
        data.append((w,di));c[a[cluster]].append((w,di))
        ids.update([a['id'],b['id']]);pp.add(a['p'])
        if 'line'in a:ll.update([a['line'],b['line']])
    if not data:return {}
    ws,ds=np.array(data).T
    ac=(1+np.sign(ds))/2
    acc=100*np.average(ac,weights=ws)
    eff=np.average(ds,weights=ws)
    stats=dict(n=len(ids),pairs=len(ds),p=len(pp),lines=len(ll),clusters=len(c),
               w=round(ws.sum(),5),diff=round(eff,6),acc=round(acc,4),
               up=int((ds>0).sum()),down=int((ds<0).sum()),flat=int((ds==0).sum()))
    cnts=[]
    for group in sorted(c):
        w,d=np.array(c[group]).T
        cnts.append([sum(w),w@d,w@np.sign(d)])
    s=np.array(cnts)
    stats.update(won=int((s[:,1]>0).sum()),lost=int((s[:,1]<0).sum()))
    rng=np.random.default_rng(seed)
    n=len(c)
    stats.update(lo='',hi='',alo='',ahi='',pplus='',pacc='',perm='')
    if draws and n>1:
        counts=rng.multinomial(draws*0+n,np.full(n,1/n),size=draws)
        sw=counts@s[:,0]
        efq=(counts@s[:,1])/sw
        aq=50+50*(counts@s[:,2])/sw
        l,h=np.quantile(efq,[.025,.975])
        ll,hh=np.quantile(aq,[.025,.975])
        stats.update(lo=round(l,6),hi=round(h,6),alo=round(ll,4),ahi=round(hh,4))
    if perm and n>1:
        fixed=2**n<=max(perm+1,32)
        rnd=2**n if fixed else perm
        if fixed:signs=((np.arange(rnd)[:,None]>>np.arange(n))%2)*2-1
        else:signs=rng.integers(0,2,size=(rnd,n),dtype=np.int8)*2-1
        def p(j):return round(float((int(not fixed)+np.count_nonzero((signs@s[:,j])>=sum(s[:,j])-1e-8))/(rnd+int(not fixed))),7)
        stats.update(pplus=p(1),pacc=p(2),perm=rnd)
    return stats

def compare(rows,getter,fields=['p','key'],**kwargs):
    r0=[r for r in rows if getter(r)!=None]
    return estimate(pairs(r0,fields),lambda a,b:getter(a)-getter(b),**kwargs)
def mutate(rows,keys,fn):
    return [dict(r,**fn(r)) for r in rows if all(r.get(u,'')!=''for u in keys)]

def groupsign(coeff,sheet,Boot=4999,rand=19999,seed=5719):
    # For statistics that can be written as weighted sums.
    v=np.array(coeff,dtype=float);k,i=np.unique(sheet,return_inverse=True)
    if v.ndim==1:v=v[:,None]
    cs=np.zeros((len(k),v.shape[1]))
    np.add.at(cs,i,v)
    rng=np.random.default_rng(seed)
    n=len(k)
    if 2**n<=rand+1:
        signs=((np.arange(2**n)[:,None]>>np.arange(n))%2)*2-1
    else:signs=np.row_stack([np.ones(n),2*rng.integers(0,2,size=(rand,n),dtype=np.int8)-1])
    pp=(signs@cs>=cs.sum(0)-1e-9).mean(0)
    return pp
