from records import *
rng=np.random.default_rng(524)
tab=table('hand.tsv','book control groups movable_pages gain null sd p')
def prep(book,strict=True):
    meta={r.name:d for r,d,t,s in records(book)}
    seq,_=corpus(book)
    groups=defaultdict(list);pages={};stats=Counter()
    for r,w in seq:
        d=meta[r.name]
        if d['hand']=='-':continue
        if r.p not in pages:
            groups[d['quire'] if strict else 0,d['language'],d['illustration']].append(len(pages))
            pages[r.p]=int(d['hand'])
        ctx=0
        for c in ' '.join(w):
            y=abc.index(c)
            stats[r.p,ctx,y]+=1
            ctx=(ctx*22+y+1)%22**3
    ids={p:i for i,p in enumerate(pages)}
    page,x,y,n=np.array([(ids[s],a,b,c) for (s,a,b),c in stats.items()]).T
    t=np.array([(meta[r.name]['folio'] or 85)%3 for r,w in seq])
    status={r.p:h for (r,w),h in zip(seq,t)}
    test=np.array([status[s]==0 for s in pages])[page]
    return (np.array(list(pages.values())),list(groups.values()),page,x,y,n,test)
train=prep('ZL')
def probe(book,strict):
    data=prep(book,strict)
    labels,groups,page,x,y,n,test=data
    h,_,pg,a,b,w,mask=train
    tr=~mask
    def conditional(ax,by,cx,dy,prior,alpha,dim):
        total=np.bincount(ax[tr],weights=w[tr],minlength=dim)
        same=np.bincount(ax[tr]*22+by[tr],weights=w[tr],minlength=dim*22)
        return (same[cx[test]*22+dy[test]]+alpha*prior)/(total[cx[test]]+alpha)
    p=1/20
    for i in range(4):p=conditional(a%22**i,b,x%22**i,y,p,24 if i else 10,22**i)
    def score(l):
        q=conditional(a+h[pg]*22**3,b,x+l[page]*22**3,y,p,32,6*22**3)
        return np.average(np.log2(q/p),weights=n[test])
    subset=set(page[test])
    movable=[[i for i in g if i in subset] for g in groups]
    movable=[g for g in movable if len(set(labels[g]))>1]
    obs=score(labels)
    if not movable:
        tab.writerow([book,'quire_lang_ill' if strict else 'lang_ill',0,0,obs,'NA','NA','NA'])
        return
    null=[]
    for _ in range(499):
        l=labels.copy()
        for g in movable:l[g]=rng.permutation(l[g])
        null.append(score(l))
    tab.writerow([book,'quire_lang_ill' if strict else 'lang_ill',len(movable),sum(map(len,movable)),obs,np.mean(null),np.std(null),(1+sum(np.array(null)>=obs-1e-12))/500])
for b in FILES:
    for strict in (True,False):probe(b,strict)
