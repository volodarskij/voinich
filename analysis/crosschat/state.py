from bifolio import *
names=['k','zero','o','y','qo','ii']
def run(ed):
    tab=defaultdict(lambda:[[] for _ in names])
    for task in range(3):
        if task==2:
            y,p,pos,data=stroke_data(ed)
        else:
            y,p,pos=original_data(ed,task)
            rows=read(analysis/'memory/sequence'/ed/'events.tsv')
        for (q,h,l,ill,leaf),ids in pos.items():
            for i in ids:
                side=data[i].side if task==2 else rows[i]['page_id']
                if side not in (leaf+'r',leaf+'v') or '-' in (h,l):continue
                for c,k in ([(0,0)] if task==0 else [(5,2)] if task==2 else [(j-1,j) for j in range(2,6)]):
                    tab[q,h,l,ill,leaf,side[-1]][c].append(float(y[i]==k)-p[i,k])
    blocks=defaultdict(list)
    for key,v in tab.items():
        if key[-1]!='r':continue
        w=tab.get(key[:-1]+('v',))
        if w and min(map(len,v+w))>=5:blocks[key[:4]].append((key[4],v,w))
    a=[]; ids=[]; groups=[]
    for key,items in sorted(blocks.items()):
        if len(items)<3:continue
        groups.append(np.arange(len(a),len(a)+len(items)))
        for leaf,v,w in items:
            ids.append((key[0],leaf))
            a.append([[np.mean(t) for t in s] for s in (v,w)])
    x=np.array(a)
    out=Path(__file__).parent
    with (out/('state_'+ed+'.tsv')).open('w') as f:
        print('q','leaf','side',*names,sep='\t',file=f)
        for id,z in zip(ids,x):
            for side,r in zip('rv',z): print(*id,side,*np.round(100*r,2),sep='\t',file=f)
    print(ed,len(x),Counter(t[0] for t in ids))
    print('v-r pp',np.round((x[:,1]-x[:,0]).mean(0)*100,2))
    for ix in groups:x[ix]-=x[ix].mean(0)
    rng=np.random.default_rng(128)
    perm=np.empty((9999,len(x)),int)
    for ix in groups:perm[:,ix]=rng.permuted(np.broadcast_to(ix,(9999,len(ix))),axis=1)
    def norm(a):return a/np.linalg.norm(a,axis=0)
    r,v=norm(x[:,0]),norm(x[:,1])
    obs=r.T@v
    sims=np.einsum('ij,bik->bjk',r,v[perm])
    print('r-to-v')
    print(np.round(obs,2))
    for j in range(6):
        print(names[j],round(obs[j,j],3),round((1+(np.abs(sims.diagonal(axis1=1,axis2=2)).max(1)>=abs(obs[j,j])).sum())/10000,4))
    # Cross-task associations for leaf means. Permute one feature relative to another.
    pairs=[(i,j)for i in range(6) for j in range(i+1,6) if i==0 or j==5]
    for label,z in [('mean',x.mean(1)),('change',x[:,1]-x[:,0])]:
        z=norm(z)
        for i,j in pairs:
            val=z[:,i]@z[:,j]
            null=z[perm,j]@z[:,i]
            pv=min(1,9*(1+(np.abs(null)>=abs(val)).sum())/10000)
            print(label,names[i],names[j],round(val,3),round(pv,4))
    for j in [0,4,5]:
        y=x.mean(1)[:,j]
        print(names[j],[(ids[i],np.round(x[i]*100,1)[:,j].tolist())for i in np.argsort(y)[[0,-1]]])
for ed in ['ZL','IT']:run(ed)
