from common import *
with (D/'pages.tsv').open() as f:pages=list(csv.DictReader(f,delimiter='\t'))
metrics=[];costs=[]
for book in ('ZL','IT'):
    for mode in ('rate','context'):
        for label in ('all','odd','H'):
            r=[t for t in pages if t['book']==book and t['mode']==mode and (label!='H' or t['section']=='H')]
            y=np.array([t['lang']=='A' for t in r])
            z=np.array([float(t['oddHighD' if label=='odd' else 'highD'])>.5 for t in r])
            metrics.append([book,mode,label,len(y),sum(y&z),sum(y&~z),sum(~y&z),sum(~y&~z),round(np.mean(y==z),5),round((z[y].mean()+1-z[~y].mean())/2,5)])
    rows=load(book);info={r['page']:r for r in rows}
    idx={p:i for i,p in enumerate(info)}
    fs=np.array([fold(r['quire']) for r in info.values()])
    x=np.zeros((len(idx),12,2,2))
    for r in rows:
        a=r['left'][-1]
        j='ynrls*'.index(a if a in 'ynrls' else '*')+6*(r['kind']=='D')
        x[idx[r['page']],j,int(r['bit']),int(r['line'])%2]+=1
    for s in (1,4,10,20,50):
        cost=0
        for f in range(4):
            t=fs==f
            prior=x[~t].sum((0,3))
            p=(prior[:,1]+.5)/(prior.sum(1)+1)
            first=x[t,:,:,1];second=x[t,:,:,0]
            z=(first[:,:,1]+s*p)/(first.sum(2)+s)
            cost-=(second[:,:,1]*np.log2(z)+second[:,:,0]*np.log2(1-z)).sum()
        costs.append([book,s,round(cost/x[:,:,:,0].sum(),6)])
save('agreement','book model subset n A_high A_low B_high B_low accuracy balanced',metrics)
save('continuous','book strength bits',costs)
