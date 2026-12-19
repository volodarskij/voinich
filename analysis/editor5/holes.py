"""Coordinate and intensity checks, without image output."""
from shapes import *
def patch(p,x,y):
    a=cv.imread(str(scan(p)),1)[:,:,1].copy()
    return a[y-60:y+60,x-60:x+60]
def component(a,bound):
    n,L,stats,c=cv.connectedComponentsWithStats((a<bound).astype('uint8'),connectivity=8)
    i=min((i for i in range(1,n) if stats[i,4]>45),key=lambda j:np.linalg.norm(c[j]-60),default=0)
    if not i:return None
    y,x=(L==i).nonzero();xy=np.stack((x,y),axis=1)-60
    return stats[i,2:],c[i]-60,xy
def iou(a,b,flip=1):
    def rel(v):
        return set(map(tuple,np.rint(v-v.mean(axis=0)).astype(int)))
    A=rel(a);B=rel(b*[flip,1])
    return len(A&B)/len(A|B)
def run():
    desc=[];near=[]
    for r in read(OUT/'reverse.tsv'):
        if r['id'] not in ('01','U442','U441'):continue
        x,y,X,Y=[int(r[k])for k in ('x','y','X','Y')]
        a=patch(r['p'],x,y);b=patch(r['q'],X,Y)
        for t in (80,85,90,95,100):
            sa,da,A=component(a,t);sb,db,B=component(b,t)
            err=np.linalg.norm(da-db*[-1,1])
            desc.append(dict(id=r['id'],threshold=t,p=r['p'],x=round(x+da[0],2),y=round(y+da[1],2),w=sa[0],h=sa[1],N=sa[2],q=r['q'],X=round(X+db[0],2),Y=round(Y+db[1],2),W=sb[0],H=sb[1],M=sb[2],rough_error=round(err,2),iou_mirror=round(iou(A,B,-1),4),iou_direct=round(iou(A,B),4)))
    write(OUT/'hole.tsv',desc)
    p='f1v';f=fol(p);z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    for wi,g,bb,t,*_ in f['glyphs']:
        w=f['words'][wi]
        if not w[0].startswith('f1v.7.') or not bb:continue
        x,y,X,Y=bb
        if w[0]=='f1v.7.w12':
            if g=='i':continue
            if g=='ch':X=min(X,2352)
            if g=='o':x=max(x,2370)
        m=contrast(z[y:Y,x:X])
        if m:near.append(dict(word=w[0],g=g,box=boxstr([x,y,X,Y]),moderate=m[0],deep=m[1],paper=m[2]))
    write(OUT/'hole_flanks.tsv',near)
if __name__=='__main__':run()
