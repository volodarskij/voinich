"""Explore the join using only polar clusters of stars. No units of text."""
from merge import *
def cluster(geo,step):
    S=[z for z in rr('large') if z['image']=='195']
    pts=np.array([degrees(float(s['x']),float(s['y']),geo) for s in S])
    # Choose the zero arbitrarily in a gap in the 4th quadrant. Choosing this
    # after clustering would yield the same groups on the circle up to phase.
    s=(pts[:,0]-285)%360
    ix=np.argsort(s);breaks=np.diff(s[ix],append=s[ix[0]]+360)>step
    if not any(breaks):return [ix],pts
    # Put a gap last. No crossing permitted by this cut.
    k=np.flatnonzero(breaks)[-1]+1
    order=np.roll(ix,-k)
    out=np.split(order,np.flatnonzero(np.roll(breaks,-k)[:-1])+1)
    return out,pts
def group_mean(deg):
    return (np.mean(wrap(deg-deg[0]))+deg[0])%360
def locate(ts):
    # Estimated direction in each sector between consecutive rows.
    def midpoint(u):
        a=u+np.diff(u,append=u[0]+360)*.5
        return a
    def grid(u):return np.roll(u,0)
    tags=[]
    for mode,j,u in schemes():
        if mode=='skip':
            # To put the empty slot before star group i one must skip after
            # the preceding group. This renumbers the same set of structures.
            tag,x,seed='absent',(j-13+1)%17+13,u+10
        else:tag,x,seed=mode,j,midpoint(u)
        delta=wrap(ts-290-seed)
        assert np.ptp(delta)<80
        res=delta-delta.mean()
        tags.append([tag,x,290+delta.mean(),np.std(delta),np.mean(abs(res)),max(abs(res))])
    return tags
def centers(pts,arr,kind):
    def one(j):
        if kind=='mean':return group_mean(pts[j,0])
        if kind=='inner':return pts[j[pts[j,1].argmin()],0]
        if kind=='outer':return pts[j[pts[j,1].argmax()],0]
    return np.array([one(q) for q in arr])
def main():
    checks=[];scores=[];test=[];slots=[]
    gold=np.array([int(q['slot'])-1 for q in rr('large') if q['image']=='195'])
    grid=list(shapes())+[(0,(C2,np.eye(2)))]
    for k,(r,g) in enumerate(grid):
        for step in np.arange(2,16.01,.5):
            arr,pts=cluster(g,step)
            cut=np.empty(len(gold),int)
            for i,grp in enumerate(arr):cut[grp]=i
            diff=np.sum((cut[None,:]==cut[:,None])!=(gold[None,:]==gold[:,None]))//2
            checks.append([k,step,len(arr),diff])
        arr,pts=cluster(g,8)
        assert len(arr)==17
        for kind in ('mean','inner','outer'):
            ts=centers(pts,arr,kind)
            tags=locate(ts)
            for q in tags:scores.append([k,kind,*q])
            baseline=tags[0]
            for label in ('merge','absent'):
                rank=sorted((z for z in tags if z[0]==label),key=lambda q:q[3])
                obs=next(z for z in rank if z[1]==19)
                test.append([k,kind,label,baseline[3],obs[3],rank.index(obs)+1,rank[0][1],rank[0][3],rank[1][1],rank[1][3]])
                if k==0:print(kind,label,'17',round(baseline[3],3),'19',round(obs[3],3),'rank',rank.index(obs)+1,'best',rank[0][1],round(rank[0][3],3))
            if k==0:
                for i,(group,a) in enumerate(zip(arr,ts)):
                    spread=np.ptp(wrap(pts[group,0]-a))
                    slots.append([kind,i+1,i+13,len(group),a,spread,wrap(ts[i]-ts[i-1]),wrap(ts[(i+1)%17]-a)])
    tbl('cluster','geometry split groups pair_errors',checks)
    tbl('star_fit','geometry sample model line phase rmse mae worst',scores)
    tbl('star_best','geometry sample model equal double rank best minimum second following',test)
    tbl('star_slots','sample k after members theta spread previous next',slots)
    print([a for a in np.arange(2,16.01,.5) if all(q[-1]==0 for q in checks if a==q[1])])
if __name__=='__main__':main()

