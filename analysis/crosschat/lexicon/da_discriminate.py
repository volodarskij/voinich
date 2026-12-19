from da_balance import *
for ed in ('ZL','IT'):
    rng=np.random.default_rng(116)
    data=dataset(ed)
    for clean in (False,True):
        v=[r for r in data if r['root']=='da' and r['left'] and (not clean or r['certain'])]
        g=defaultdict(list)
        for t in v:g[t['hand'],t['lang'],t['ill'],t['left']].append(t)
        scores=defaultdict(list);synthetic=[];passage=[]
        for key,z in g.items():
            inside=[t for t in z if not t['end']]
            finals=[t for t in z if t['end']]
            if not inside or not finals:continue
            n=len(inside);h=len(finals)
            a=sum(t['I'] for t in inside);b=sum(t['M']for t in inside)
            for t in finals:scores[key[:3]].append(((a+1)/(n+2),t['M'],t['I']))
            idx=rng.integers(n,size=(9999,h))
            old=np.array([t['M'] for t in inside])[idx]
            orig=np.array([t['I'] for t in inside])[idx]
            syn=orig|old
            synthetic.append(np.column_stack([old.sum(1),orig.sum(1),syn.sum(1)]))
            passage.extend((r,key)for r in finals)
        fake=np.sum(synthetic,axis=0)
        assert np.all(fake[:,0]+fake[:,1]==fake[:,2])
        print(ed,clean,'artificial mean M,I,expanded M',np.round(fake.mean(0),2))
        for kind in ('M','I','both'):
            null=np.zeros(19999);obs=0;n=0
            for z in scores.values():
                a,m,i=np.array(z).T;b={'M':m,'I':i,'both':m+i}[kind];b=b.astype(bool)
                if b.all()or not b.any():continue
                k=b.sum();obs+=a[b].sum()-a.mean()*k;n+=k
                null+=rng.permuted(np.broadcast_to(a,(19999,len(a))),axis=1)[:,:k].sum(1)-a.mean()*k
            print(kind,n,round(obs/n,4),np.round(np.quantile(null/n,[.025,.975]),4),(1+sum(null>=obs-1e-10))/20000)
