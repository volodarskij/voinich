from wheel_pair import *
extra=[((649,289,679,322),(748,237,790,282)),((1253,556,1292,587),(1278,653,1331,701)),((987,1120,1017,1159),(859,1149,905,1191)),((442,932,487,961),(387,808,440,858))]
for th in (130,150,170):
    print('threshold',th)
    for j,(a,b) in enumerate(extra):
        pts=[]
        for x,y,u,v in [a,*boxes[j*2:j*2+2],b]:
            yy,xx=np.where(A[y:v,x:u]<th)
            pts.append([xx.mean()+x,yy.mean()+y])
        pts=np.array(pts)
        z=pts[3]-pts[0];axis=np.array([z[1],-z[0]])/np.linalg.norm(z)
        val=(pts-pts[0])@axis
        print(j+1,np.round(val[1:3],2),round(val[2]-val[1],2))
