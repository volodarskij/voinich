from bifolio import *
for ed in ('ZL','IT'):
    sides=read(Path(__file__).with_name('state_'+ed+'.tsv'))
    pages=[r['leaf']+r['side'] for r in sides]
    rows=read(analysis/'memory/sequence'/ed/'events.tsv')
    events=defaultdict(list)
    for task,c in [(0,0),(1,5)]:
        y,p,pos=original_data(ed,task)
        for i,r in enumerate(rows):
            if int(r['task'])==task and r['page_id'] in pages:
                events[r['page_id'],task].append((int(r['line']),float(y[i]==c),p[i,c]))
    groups=defaultdict(list)
    for i,pg in enumerate(pages[::2]):
        row=next(r for r in rows if r['page_id']==pg)
        groups[tuple(row[k] for k in ('q','hand_id','lang','ill'))].append(i)
    rng=np.random.default_rng(411)
    z=np.full((2,110,501,2,2),np.nan)
    for i,pg in enumerate(pages):
        lines=sorted({a for j in [0,1] for a,b,c in events[pg,j]})
        masks=rng.integers(2,size=(len(lines),501))
        for j in [0,1]:
            ev=events[pg,j]
            a,b,c=np.array(ev).T
            m=masks[[lines.index(t) for t in a]]
            for d in [0,1]:
                sel=(m==d);sel[:,0]=True
                z[j,i,:,d]=np.divide(sel.T@np.stack([b,b-c],1),np.maximum(1,sel.sum(0)[:,None]))
                z[j,i,sel.sum(0)==0,d]=np.nan
    def corr(x,y):
        for ix in groups.values():
            valid=np.isfinite(x[ix]+y[ix])
            for v in x,y:
                v[ix]-=np.where(valid,v[ix],0).sum(0)/valid.sum(0).clip(1)
        return np.nansum(x*y,0)/np.sqrt(np.nansum(np.where(np.isfinite(y),x*x,0),0)*np.nansum(np.where(np.isfinite(x),y*y,0),0))
    print(ed)
    for col in [0,1]:
        a,b=z[:,:,:,: ,col].reshape(2,55,2,501,2)
        print('raw' if col==0 else 'adjusted')
        for label,u,v in [('level',a.mean(1),b.mean(1)),('change',a[:,1]-a[:,0],b[:,1]-b[:,0]),('qo r/v',b[:,0],b[:,1])]:
            r=corr(u[:,:,0].copy(),v[:,:,1].copy())
            print(label,'all',round(r[0],3),'split median',round(np.median(r[1:]),3))
        if col==0:
            for leaf in ['f10','f38','f75','f83']:
                i=pages.index(leaf+'r')//2
                print(leaf,'k,qo',np.round([a[i,:,0,0],b[i,:,0,0]],3).tolist())
