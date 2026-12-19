from pathlib import Path
import numpy as np,csv,re
from collections import defaultdict
D=Path(__file__).resolve().parent
def read(n):
    with (D/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(n,h,r):
    with (D/(n+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(h.split());out.writerows(r)
def distance(x,y):return np.sqrt(((x-y)**2).sum(-1))
pro=read('profiles');res=[];records=[]
for b in ['ZL','IT']:
    meta={r['page']:r for r in pro if r['book']==b}
    gs=defaultdict(list)
    for p,r in meta.items():
        v=p[:-1]+'v'
        if re.fullmatch('f[0-9]+r',p) and v in meta and meta[v]['quire']==r['quire']:gs[r['quire']].append((p,v))
    scores=[]
    for q,g in gs.items():
        if len(g)<3:continue
        vals=np.array([[list(map(float,list(meta[p].values())[-12:])) for p in t] for t in g])
        n=np.array([[[int(meta[p][k]) for k in ('Q','D')] for p in t] for t in g])
        tag=[tuple(meta[p][k] for p in t for k in ['hand','lang','section']) for t in g]
        d=distance(vals[:,None,0],vals[None,:,1])
        for i,(r,v) in enumerate(g):
            records.append([b,q,r,v,round(d[i,i],6),g[np.argmin(d[i])][1],1+sum(d[i]<d[i,i]),len(g)])
        # Pair whole leaves by proximity of observation counts, without reading codes.
        taken=set()
        for dif,i,j in sorted((np.linalg.norm(np.log1p(n[i])-np.log1p(n[j])),i,j) for i in range(len(g)) for j in range(i) if tag[i]==tag[j]):
            if i in taken or j in taken:continue
            taken.update([i,j])
            m=np.minimum(n[i],n[j])
            if not m.sum():continue
            # Rebuild profiles using equal numbers per kind on corresponding sides.
            scores.append((g[i],g[j],m))
    events=defaultdict(list)
    with (D.parent/'modifiers'/(b+'.tsv')).open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            j='ynrls'.find(r['left'][-1])%6
            events[r['page'],r['kind']].append(2*j+int(r['bit']))
    total=np.array([np.bincount(sum((v for (p,l),v in events.items() if l==k),[]),minlength=12).reshape(6,2) for k in 'QD'])
    prior=(total[:,:,1]+.5)/(total.sum(2)+1)
    rng=np.random.default_rng(73);diffs=[]
    for u,v,m in scores:
        profiles=[]
        for pair in [u,v]:
            for h,p in enumerate(pair):
                a=[]
                for l,k in enumerate('QD'):
                    vals=np.array(events[p,k],int);size=m[h,l]
                    subs=vals[np.argsort(rng.random((250,len(vals))),axis=1)[:,:size]]
                    c=np.bincount((subs+12*np.arange(250)[:,None]).ravel(),minlength=3000).reshape(250,6,2)
                    a.append((c[:,:,1]+4*prior[l])/(c.sum(2)+4))
                profiles.append(np.hstack(a))
        x,y,z,t=profiles
        real=(distance(x,y)+distance(z,t))*.5
        fake=(distance(x,t)+distance(z,y))*.5
        diffs.append((real.mean(),fake.mean()))
    a=np.array(diffs);d=a[:,1]-a[:,0]
    null=rng.choice([-1,1],(19999,len(d)))@d
    res.append([b,len(d),*np.round(a.mean(0),6),int(sum(d>0)),(1+sum(null>=d.sum()))/20000])
save('equal','book pairs actual crossed wins p',res)
save('leaves','book quire recto verso distance nearest rank candidates',records)
edges=read('edges')
x={(e['from'],e['to']):float(e['distance']) for e in edges if e['book']=='ZL'}
a=[(x[e['from'],e['to']],float(e['distance']),e['from'],e['to']) for e in edges if e['book']=='IT']
save('jumps','from to ZL IT',[[u,v,round(z,5),round(i,5)] for z,i,u,v in sorted(a,key=lambda t:-min(t[:2]))])
