from run import *
out=[];examples=[]
for book in ('ZL','IT'):
    lines={r.name:r for r in read(book) if r.kind in ('P0','P1')}
    data=defaultdict(list)
    for q,p,u,v,*_ in make(book)['line']:
        a,b=lines[u],lines[v]
        d=np.array(list(map(len,a.words)))-np.array(list(map(len,b.words)))
        data['all'].append((q,d))
        if not (a.end or b.end or a.start or b.start) and all(c=='.' for c in a.cuts+b.cuts):
            data['interior'].append((q,d))
            if len(d)>=8:data['long'].append((q,d))
            i=len(d)//2
            examples.append([book,u,v,*[sum(map(len,w)) for w in (a.words[:i],a.words[i:],b.words[:i],b.words[i:])]])
    for label,g in data.items():
        rng=np.random.default_rng(65)
        sim=np.empty((len(g),1000))
        for j,(q,d) in enumerate(g):
            i=len(d)//2
            a=np.tile(d,(1000,1))
            a[1:]*=rng.choice([-1,1],(999,len(d)))
            sim[j]=.5-.5*np.sign(a[:,:i].sum(1)*a[:,i:].sum(1))
        v=sim.mean(0)
        out.append([book,label,len(g),int(sum(sim[:,0]==1)),int(sum(sim[:,0]==.5)),round(v[0],5),round(v[1:].mean(),5),np.mean(v>=v[0])])
save('length','book subset n opposite ties score null p',out)
save('length_pairs','book u v leftU rightU leftV rightV',examples)
