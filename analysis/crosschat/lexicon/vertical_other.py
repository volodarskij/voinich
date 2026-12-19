from vertical import points,edges,groups,np,defaultdict
k=np.array([r['k'] for r in points],dtype=np.int8)
for tag,v in edges.items():edges[tag]=[(i,j)for i,j in v if points[i]['mask']!=points[j]['mask']]
for mode in ['mask','line','local','zone']:
    cells=defaultdict(list)
    for i,r in enumerate(points):
        key={'mask':r['mask'],'line':r['line'],'local':(r['mask'],int(r['line'].split('.')[1])//8),'zone':(r['mask'],int(r['x']//600))}[mode]
        cells[r['page'],key].append(i)
    rng=np.random.default_rng(433)
    sims=np.broadcast_to(k,(3999,len(k))).copy()
    for g in cells.values():
        if len(set(k[g]))>1:sims[:,g]=rng.permuted(sims[:,g],axis=1)
    def score(pairs):
        i,j=np.array(pairs).T
        return np.mean(k[i]==k[j])-np.mean(sims[:,i]==sims[:,j],axis=1)
    near=score(edges['1near']);far=score(edges['1far'])
    for name,e in [('left',score(edges['left'])),('near',near),('far',far),('difference',near-far)]:
        print(mode,name,round(e.mean(),4),(1+sum(e<=1e-10))/4000)
    if mode=='mask':
        by=defaultdict(list)
        for i,j in edges['1near']:
            by[points[i]['page']].append((i,j))
        for pref in [('f7','f8'),('f10','f11')]:
            pairs=[(i,j)for p,v in by.items()if p.startswith(pref) for i,j in v]
            print(pref,len(pairs),score(pairs).mean())
