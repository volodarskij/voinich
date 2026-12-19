from wheel_components import *
from scipy.ndimage import binary_fill_holes
boxes=[(685,256,711,300),(717,256,749,303),(1267,590,1314,616),(1260,616,1310,653),(942,1143,985,1188),(906,1142,938,1184),(408,898,460,925),(410,868,466,897)]
rows=[]
for j,(x,y,u,v) in enumerate(boxes):
    crop=A[y:v,x:u]
    pos=np.array([(x+u)/2-850,(y+v)/2-710]);rad=pos/np.linalg.norm(pos);tan=np.array([-rad[1],rad[0]])
    for th in [130,150,170]:
        ink=crop<th
        Y,X=np.where(ink);z=np.array([X+x-850,Y+y-710])
        d=rad@z;t=tan@z
        loops=binary_fill_holes(ink)&~ink
        L,n=label(loops)
        regions=[]
        for i in range(1,n+1):
            yy,xx=np.where(L==i)
            regions.append((len(xx),round(float(rad@np.array([xx.mean()+x-850,yy.mean()+y-710])-np.median(d)),1)))
        center=np.average(d);diff=d[t<np.median(t)].mean()-d[t>=np.median(t)].mean()
        rows.append(dict(rep=j//2+1,slot=j%2+7,threshold=th,center=round(center,2),extent=round(np.ptp(d),1),skew=round(diff,2),loops=str(sorted(regions,reverse=True)[:2])))
write(D/'wheel_pair.tsv',rows)
