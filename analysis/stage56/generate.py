from source import *
part=int(sys.argv[1]) if len(sys.argv)>1 else 0
for rows in books.values():
    for r in rows:r.train=fold[r.f]!=part
if part:
    base_table=table
    def table(name,cols):return base_table('fold'+str(part)+'_'+name,cols)
train=words('ZL',True)
test={b:words(b,False) for b in books}
pred=table('predictions.tsv','split model rank word score ZL IT')
summary=table('generation.tsv','split model book N hits tokens unseen_types reachable')
missing=table('missing.tsv','split null word length train_expected ZL IT')
gaps=table('gaps.tsv','split null book candidates exceptions expected_test observed_test')
# Whole-word bigram model with a separate start/end marker.
T=np.full((21,21),.5)
for w,n in train.items():
    a=[0]+[abc.index(c) for c in w]+[0]
    np.add.at(T,(a[:-1],a[1:]),n)
T=T/T.sum(1,keepdims=True)
tri=np.zeros((21,21,21))
for w,n in train.items():
    a=[0,0]+[abc.index(c) for c in w]+[0]
    np.add.at(tri,(a[:-2],a[1:-1],a[2:]),n)
tri=(tri+10*T[None,:,:])/(tri.sum(2,keepdims=True)+10)
def trigram(vocab,l,n,shape):
    # Evaluate all candidate strings in blocks, with two boundary markers on the left.
    parts=[np.array([[abc.index(c) for c in s] for s in group],dtype=np.int16) for group in vocab]
    out=np.ones(math.prod(shape))
    for st in range(0,len(out),50000):
        ix=np.arange(st,min(len(out),st+50000))
        ids=np.unravel_index(ix,shape)
        chars=np.zeros((len(ix),l+3),dtype=np.int16)
        chars[:,2:-1]=np.hstack([p[j] for p,j in zip(parts,ids)])
        out[ix]=tri[chars[:,:-2],chars[:,1:-1],chars[:,2:]].prod(1)
    return out.reshape(shape)*n/out.sum()
for how in ['ends','thirds']:
    pool=defaultdict(list);absent=defaultdict(list);possible=Counter()
    for l in sorted(set(map(len,train))):
        ws=[w for w in train if len(w)==l]
        data=[split(w,how) for w in ws]
        vocab=[sorted(set(c)) for c in zip(*data)]
        ids=[{w:i for i,w in enumerate(v)} for v in vocab]
        a=np.zeros(list(map(len,vocab)))
        for w,t in zip(ws,data):a[tuple(d[s] for d,s in zip(ids,t))]=train[w]
        for b,c in test.items():
            possible[b]+=sum(len(w)==l and w not in train and all(s in d for s,d in zip(split(w,how),ids)) for w in c)
        n=a.sum()
        start=a.sum((1,2));mid=a.sum((0,2));end=a.sum((0,1))
        sm=a.sum(2);me=a.sum(0)
        ind=start[:,None,None]*mid[None,:,None]*end[None,None,:]/n**2
        chain=sm[:,:,None]*me[None,:,:]/mid[None,:,None]
        # Smooth both conditional tables with 5 observations from the marginal.
        smooth=start[:,None,None]*((sm+5*mid/n)/(start[:,None]+5))[:,:,None]*((me+5*end/n)/(mid[:,None]+5))[None,:,:]
        assert all(np.isclose(v.sum(),n) for v in [ind,chain,smooth])
        def word(index):
            return ''.join(v[j] for v,j in zip(vocab,np.unravel_index(index,a.shape)))
        for name,E in [('independent',ind),('chain',chain)]:
            for index in np.flatnonzero((a==0)&(E>=5)):
                absent[name].append((float(E.flat[index]),word(index),n))
        def internal(s):
            z=list(map(abc.index,s))
            return T[z[:-1],z[1:]].prod()
        u,v,w=[[list(map(abc.index,s)) for s in vv] for vv in vocab]
        link=lambda a,b:T[np.array([i[-1] for i in a])[:,None],np.array([j[0] for j in b])]
        left=np.array([internal(s)*T[0,z[0]] for s,z in zip(vocab[0],u)])
        center=np.array(list(map(internal,vocab[1])))
        right=np.array([internal(s)*T[z[-1],0] for s,z in zip(vocab[2],w)])
        mark=(left[:,None]*link(u,v)*center)[:,:,None]*(link(v,w)*right)[None,:,:]
        mark*=n/mark.sum()
        for name,S in [('independent',ind),('chain',smooth),('bigram',mark),('trigram',trigram(vocab,l,n,a.shape))]:
            S[a>0]=0
            idx=np.argsort(-S.ravel(),kind='stable')[:1000]
            pool[name].extend((float(S.flat[i]),word(i)) for i in idx if S.flat[i]>0)
    for name in ['independent','chain']:
        zeros=sorted(absent[name],reverse=True)
        for val,w,n in zeros:missing.writerow([how,name,w,len(w),val,*[c[w] for c in test.values()]])
        for b,c in test.items():
            sizes=Counter()
            for w,num in c.items():sizes[len(w)]+=num
            gaps.writerow([how,name,b,len(zeros),sum(w in c for val,w,n in zeros),sum(val*sizes[len(w)]/n for val,w,n in zeros),sum(c[w] for val,w,n in zeros)])
    for name,lst in pool.items():
        top=sorted(lst,reverse=True)[:1000]
        assert not set(w for s,w in top)&set(train)
        for rank,(s,w) in enumerate(top,1):pred.writerow([how,name,rank,w,s,test['ZL'][w],test['IT'][w]])
        for b,c in test.items():
            for n in [100,1000]:
                ws=[w for s,w in top[:n]]
                summary.writerow([how,name,b,n,sum(w in c for w in ws),sum(c[w] for w in ws),len(c.keys()-train.keys()),possible[b]])
