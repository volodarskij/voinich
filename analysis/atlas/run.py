from pathlib import Path
import numpy as np,csv,json,re,math
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
def read(name):
    with (D.parent/name).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(cols.split());out.writerows(rows)
def ari(x,y):
    def pairs(v):return sum(n*(n-1)/2 for n in Counter(v).values())
    n=len(x);u,v=pairs(x),pairs(y);e=u*v/(n*(n-1)/2)
    return (pairs(zip(x,y))-e)/(.5*(u+v)-e)
def dist(x):return np.sqrt(((x[:,None]-x[None,:])**2).sum(2))
def cluster(x,d,k,rng):
    best=np.inf
    for _ in range(50):
        c=x[rng.choice(len(x),k,replace=False)]
        for j in range(60):
            a=((x[:,None]-c)**2).sum(2).argmin(1)
            if len(set(a))!=k:break
            new=np.array([x[a==i].mean(0) for i in range(k)])
            if np.allclose(new,c):break
            c=new
        score=((x-c[a])**2).sum()
        if score<best and len(set(a))==k:best=score;z=a.copy()
    s=[]
    for i,g in enumerate(z):
        h=sum(z==g)
        if h==1:s.append(0);continue
        u=d[i,z==g].sum()/(h-1);v=min(d[i,z==l].mean() for l in range(k) if l!=g)
        s.append((v-u)/max(u,v))
    return z,np.mean(s)
def route(cost):
    n=len(cost)
    states={(1<<i,i):(0.,[i]) for i in range(n)}
    for mask in range(1,1<<n):
        for i in range(n):
            if (mask,i) not in states:continue
            val,path=states[mask,i]
            for j in range(n):
                if mask>>j&1:continue
                key=(mask|1<<j,j);v=val+cost[i,j]
                if key not in states or v<states[key][0]:states[key]=v,path+[j]
    return min(states[(1<<n)-1,i] for i in range(n))[1]
def compare(book,model,mat):
    rng=np.random.default_rng(72)
    leaves=defaultdict(list)
    for p in pages:
        m=re.fullmatch('f([0-9]+)r',p)
        if m and p[:-1]+'v' in ids and meta[p]['quire']==meta[p[:-1]+'v']['quire']:
            leaves[meta[p]['quire']].append(int(m[1]))
    values=defaultdict(list)
    for q,nums in leaves.items():
        n=len(nums)
        if n<3:continue
        nums=np.array(sorted(nums));rr=np.array([ids['f%dr'%i] for i in nums]);vv=np.array([ids['f%dv'%i] for i in nums])
        rv=mat[np.ix_(rr,vv)];vr=rv.T
        order=route(vr)
        links=np.zeros((n,n));links[order[:-1],order[1:]]=1
        routes.append([book,model,q,n,','.join(map(str,nums[order])),sum(np.diff(nums[order])==1)])
        starts=np.where(np.diff(nums)==1)[0]
        for control in ['quire','matched']:
            g=defaultdict(list)
            for i,v in enumerate(vv):
                key=tuple(meta[pages[j]][k] for j in (rr[i],v) for k in ('hand','lang','section')) if control=='matched' else ()
                g[key].append(i)
            perm=np.tile(np.arange(n),(2000,1))
            for sub in g.values():
                perm[1:,sub]=rng.permuted(perm[1:,sub],axis=1)
            movable=[i for sub in g.values() if len(sub)>1 for i in sub]
            if movable:
                score=rv[movable,perm[:,movable]]
                values[control,'rectoVerso'].append(score)
            a=[i for i in starts if i in movable or i+1 in movable]
            if not a:continue
            u=perm[:,a];v=perm[:,np.array(a)+1]
            values[control,'nextDistance'].append(vr[u,v])
            values[control,'routeHits'].append(links[u,v])
            c=vr.copy();np.fill_diagonal(c,np.inf)
            values[control,'nearestHits'].append((c.argmin(1)[u]==v).astype(float))
            if control=='quire' and model=='profile':
                for i in starts:edges.append([book,q,pages[vv[i]],pages[rr[i+1]],c[i,i+1],pages[rr[c[i].argmin()]],(c[i]<c[i,i+1]).sum()+1,n-1])
    for (control,test),v in values.items():
        a=np.concatenate(v,axis=1);s=a.mean(1)
        p=np.mean(s>=s[0]-1e-10) if 'Hits' in test else np.mean(s<=s[0]+1e-10)
        checks.append([book,model,control,test,a.shape[1],round(s[0],6),round(s[1:].mean(),6),p])
def entropy(p):return -p*math.log2(p)-(1-p)*math.log2(1-p)
profiles=[];checks=[];routes=[];edges=[];sil=[];dataset={};labels={}
for book in ('ZL','IT'):
    rng=np.random.default_rng(71)
    meta={r['page']:r for r in read('regimes/pages.tsv') if r['book']==book and r['mode']=='context'}
    pages=list(meta);ids={p:i for i,p in enumerate(pages)}
    x=np.zeros((len(pages),2,6,2));s=np.zeros((len(pages),2,2))
    a=read('modifiers/'+book+'.tsv');b=read('recurrence/'+book+'.tsv')
    assert len(a)==len(b)
    for r,t in zip(a,b):
        assert all(r[j]==t[j] for j in ('page','line','word','kind','bit'))
        i=ids[r['page']];k=int(r['kind']=='D');c='ynrls'.find(r['left'][-1]);y=int(r['bit']);p=float(t['base'])
        x[i,k,c,y]+=1;s[i,k]+=[y-p,p*(1-p)]
    S=s[:,:,0]/(2+s[:,:,1])
    pri=(x[:,:,:,1].sum(0)+.5)/(x.sum((0,3))+1)
    ctx=(x[:,:,:,1]+4*pri)/(x.sum(3)+4)
    num=x.sum((2,3));rate=(x[:,:,:,1].sum(2)+.5)/(num+1)
    X=ctx.reshape(len(x),-1)
    X=X-X.mean(0);d=dist(X);sd=dist(S)
    u,sv,vt=np.linalg.svd(X,full_matrices=False)
    coords=X@vt[:2].T
    for j in (0,1):
        if vt[j,abs(vt[j]).argmax()]<0:coords[:,j]*=-1
    best=-1
    for k in range(2,9):
        z,v=cluster(X,d,k,rng)
        row=[book,k,round(v,5)]
        for key in ('lang','hand','section','quire'):
            valid=[i for i,p in enumerate(pages) if meta[p][key]!='-']
            row.append(round(ari(z[valid],[meta[pages[i]][key] for i in valid]),5))
        sil.append(row)
        if v>best:best=v;choice=z.copy()
    labels[book]=dict(zip(pages,choice))
    dataset[book]=dict(var=round(100*(sv[:2]**2).sum()/(sv**2).sum(),1),points=[])
    for i,p in enumerate(pages):
        m=meta[p];near=np.argsort(d[i]);near=[pages[j] for j in near if j!=i][:5]
        row=[p,m['quire'],m['lang'],m['hand'],m['section'],int(choice[i])+1,*map(int,num[i]),*np.round([*S[i],*rate[i],*map(entropy,rate[i]),*coords[i]],5),','.join(near)]
        dataset[book]['points'].append(row)
        profiles.append([book,*row,*np.round(ctx[i].ravel(),5)])
    compare(book,'profile',d);compare(book,'residual',sd)
save('profiles','book page quire lang hand section group Q D Sq Sd Pq Pd Hq Hd PC1 PC2 near Qy Qn Qr Ql Qs Qother Dy Dn Dr Dl Ds Dother',profiles)
save('clusters','book k silhouette langARI handARI sectionARI quireARI',sil)
save('checks','book model control test n observed expected p',checks)
save('routes','book model quire n shortestPath hits',routes)
save('edges','book quire from to distance nearest rank candidates',edges)
(D/'data.json').write_text(json.dumps(dataset))
ps=sorted(set(labels['ZL'])&set(labels['IT']))
print(len(ps),ari(*[[labels[b][p] for p in ps] for b in labels]))
(D/'atlas.html').write_text((D/'template.html').read_text().replace('DATA_HERE',(D/'data.json').read_text()))
