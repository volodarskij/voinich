from common import *
def logprob(x,p,pi):
    return x[:,:,1]@np.log(p.T)+x[:,:,0]@np.log(1-p.T)+np.log(pi)
def post(z):
    v=np.exp(z-z.max(1,keepdims=True))
    return v/v.sum(1,keepdims=True)
def fit(x,k,rng):
    globalp=(x[:,:,1].sum(0)+.5)/(x.sum((0,2))+1)
    best=-np.inf
    for _ in range(5 if k>1 else 1):
        a=rng.dirichlet(np.full(k,.25),len(x))
        for it in range(80):
            p=(a.T@x[:,:,1]+4*globalp)/(a.T@x.sum(2)+4)
            pi=(a.sum(0)+1)/(len(x)+k)
            z=logprob(x,p,pi)
            h=post(z)
            if np.max(abs(a-h))<1e-6:break
            a=h
        score=np.logaddexp.reduce(z,axis=1).sum()+4*(globalp*np.log(p)+(1-globalp)*np.log(1-p)).sum()+np.log(pi).sum()
        if score>best:best=score;model=(p,pi)
    return model
scores=[];assign=[];params=[]
for book in ['ZL','IT']:
    rows=load(book);info={r['page']:r for r in rows}
    pages=list(info);idx={p:i for i,p in enumerate(pages)}
    fs=np.array([fold(info[p]['quire']) for p in pages])
    for mode in ('rate','context'):
        rng=np.random.default_rng(68)
        names=['Q','D'] if mode=='rate' else [k+x for k in 'QD' for x in 'ynrls*']
        x=np.zeros((len(pages),len(names),2));first=x.copy()
        for r in rows:
            a=r['left'][-1];key=r['kind']+('' if mode=='rate' else a if a in 'ynrls' else '*')
            i=idx[r['page']],names.index(key),int(r['bit'])
            x[i]+=1
            if int(r['line'])%2:first[i]+=1
        second=x-first
        for k in ([1,2] if mode=='rate' else [1,2,3,4,6,8,16]):
            cost=np.zeros(len(x));oddprob=np.zeros(len(x));cluster=np.zeros(len(x))
            for f in range(4):
                t=fs==f;p,pi=fit(x[~t],k,rng)
                if k==2:
                    # Align labels by average probability of d, without using Currier.
                    order=np.argsort(p[:,len(names)//2:].mean(1))
                    p,pi=p[order],pi[order]
                    for j,v in enumerate(p):
                        for name,a in zip(names,v):params.append([book,mode,f,j,name,round(a,5)])
                    cluster[t]=post(logprob(x[t],p,pi))[:,1]
                    oddprob[t]=post(logprob(first[t],p,pi))[:,1]
                pred=post(logprob(first[t],p,pi))@p
                cost[t]=-(second[t,:,1]*np.log2(pred)+second[t,:,0]*np.log2(1-pred)).sum(1)
            if k==1:ref=cost.copy()
            scores.append([book,mode,k,int(second.sum()),round(cost.sum()/second.sum(),6),round((ref-cost).sum()/second.sum(),6)])
            if k==2:
                for i,page in enumerate(pages):
                    r=info[page]
                    assign.append([book,mode,page,r['quire'],r['lang'],r['hand'],r['ill'],int(x[i].sum()),int(first[i].sum()),round(cluster[i],7),round(oddprob[i],7)])
save('prediction','book mode K n bits gain',scores)
save('pages','book mode page quire lang hand section n oddN highD oddHighD',assign)
save('params','book mode fold cluster context p',params)
