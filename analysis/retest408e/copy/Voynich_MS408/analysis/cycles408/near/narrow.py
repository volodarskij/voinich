"""A conservative variant of the area test based only on possible star centres."""
from points import *
from dark import corr
def valid(v,pts,edge):
    # Keep the region that can contain centres, outside the central disk, and
    # exclude paint entering within 5 pixels of the region's edges.
    x=np.arange(int(v[:,0].min()-2),int(v[:,0].max()+3))
    y=np.arange(int(v[:,1].min()-2),int(v[:,1].max()+3))
    a,b=np.meshgrid(x,y)
    p=np.stack([a.ravel(),b.ravel()],axis=1)
    def distance(u,w):
        t=w-u
        return ((p[:,1]-u[1])*t[0]-(p[:,0]-u[0])*t[1])/np.linalg.norm(t)
    m=np.min([distance(u,w) for u,w in zip(v,np.roll(v,-1,axis=0))],axis=0)
    return p[m>=edge]
def run():
    v=rr('trace_vertices')
    c=rr('wedges')
    area=[];tests=[]
    for m in ['green','narrow','wide','RGB']:
        for gap in [0,8,15]:
            totals={};wanted={}
            for i in range(1,13):
                t=np.array([[float(w[z]) for z in ('x','y')] for w in v if int(w['wedge'])==i and w['method']==m])
                xy=valid(t,None,gap)
                r=np.hypot(*(xy-C1).T)
                for a,b in [(170,780),(195,720),(220,675),(250,650)]:
                    num=np.sum((r>=a)&(r<=b))
                    n=int(c[i-1]['count'])
                    area.append([i,m,gap,a,b,num,n])
                    totals.setdefault((a,b),[]).append(num)
                    wanted.setdefault((a,b),[]).append(n)
            for (a,b),z in totals.items():
                x=np.array(z);y=np.array(wanted[a,b])
                assert min(x)>5000
                t=corr(x,y)
                ind=np.arange(12)
                seq=[corr(x,y[(shift+d*ind)%12]) for shift,d in itertools.product(range(12),[1,-1])]
                cc=[corr(x[ind!=i],y[ind!=i]) for i in ind]
                tests.append([m,gap,a,b,t,min(cc),max(cc),sum(z>=t-1e-9 for z in seq),len(seq)])
    tbl('restricted_area','wedge method clearance low high area count',area)
    tbl('restricted_fit','method clearance low high corr min max ge n',tests)
    print('r',np.round(np.array(tests)[:,4:].astype(float).min(0),2),np.round(np.array(tests)[:,4:].astype(float).max(0),2))
if __name__=='__main__':run()

