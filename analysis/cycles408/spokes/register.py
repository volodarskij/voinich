"""Blue show-through gives the starting position. Red attenuation on the
opposite side gives local offsets. Fit excludes all disputed positions plus 32px.
"""
from through import *
def features(x):
    red=smooth(x[:,:,0],2)
    bg=smooth(np.clip(red,167,210),23)+3
    d=bg-red
    return np.clip(d,0,45),np.clip(d,-4,14)*(1-np.clip(d-6,0,32)/32)
def plane(jobs):
    keep=jobs[:,4]>.14
    X=np.column_stack([jobs[:,:2]-960,np.ones(len(jobs))])
    for d in [18,11,8,7,7]:
        M=np.linalg.lstsq(X[keep],jobs[keep,2:4],rcond=None)[0]
        e=np.linalg.norm(X@M-jobs[:,2:4],axis=1)
        keep=(e<=d)&(jobs[:,4]>.14)
    return M,e,keep
def reg():
    anchors0=list(anchors())
    spots=[r for r in anchors0 if r[6]!='clear']
    disputed=np.array([r[4:6] for r in spots])-T+960
    a,b,u,v=input_arrays();rough=locate(u,v,960,960,560,extra=220,step=2)
    A,F=features(a)
    R,H=features(b)
    fits=[];z=[];rows=[];samples=[];diag=[]
    for w in (114,152,194):
        jobs=[]
        for j,i in product(range(8),repeat=2):
            x,y=960-420+120*i,960-420+120*j
            if A[y-w:y+w,x-w:x+w].std()<3:continue
            m,n,s=locate(A,H,x,y,w,*rough[:2],42)
            test=(np.max(np.abs([x,y]-disputed),axis=1)<=w+32).any()
            jobs.append([x,y,m,n,s,test])
        jobs=np.array(jobs)
        ishold=jobs[:,5].astype(bool)
        train=jobs[~ishold]
        M,e,keep=plane(train)
        K,E,adopt=plane(jobs)
        independent=np.linalg.norm(np.column_stack([jobs[:,:2]-960,np.ones(len(jobs))])@M-jobs[:,2:4],axis=1)
        reported=ishold&(jobs[:,4]>.14)
        fits.append(M)
        diag.append([w,*rough,len(train),keep.sum(),ishold.sum(),reported.sum(),(independent[reported]<9).sum(),np.median(independent[reported]),np.quantile(independent[reported],.9),*M.ravel()])
        for (x,y,m,n,c,d),u0 in zip(jobs,independent):
            rows.append([w,int(x),int(y),m,n,c,int(d),u0])
        for item,uv in zip(spots,disputed):
            x,y=np.rint(uv).astype(int)
            prior=np.r_[uv-960,1]@M
            for a0,b0,mode in [(A,H,'paint_to_pale'),(F,R,'pale_to_ink'),(A,H[:,::-1],'unmirrored')]:
                m,n,s=locate(a0,b0,x,y,w,*rough[:2],42)
                samples.append([w,item[0],mode,prior[0],prior[1],m,n,s,np.linalg.norm(prior-[m,n])])
            dx,dy=prior
            z.append([item[0],w,item[4],item[5],8100-item[4]-dx,item[5]+dy])
    for item,uv in zip(spots,disputed):
        x,y=item[4:6]
        guess=np.median(np.stack([np.r_[uv-960,1]@M for M in fits]),axis=0)
        q=uv+guess
        print(item[0],np.round([8100-x-guess[0],y+guess[1]],2),end=' ')
        # Darkest red channel intensity and local medians, before/after mirroring.
        for rad in (5,12,22):
            yy,xx=np.mgrid[-rad:rad+1,-rad:rad+1]
            vals=[]
            for source,c in [(a,uv),(b,q)]:
                i,j=np.round(c).astype(int)
                pix=source[j+yy,i+xx,0][xx*xx+yy*yy<=rad*rad]
                vals.extend([pix.min(),np.quantile(pix,.05),np.median(pix)])
            if rad==12:print(vals[0],vals[3])
            rev=[8100-x-guess[0],y+guess[1]]
            yield [item[0],rad,x,y,*rev,*vals]
    table('models','halfwindow roughdx roughdy bluecc ntrain fit hold valid correct median p90 ax ay bx by cx cy',diag)
    table('registration','halfwindow x y dx dy ncc hold error',rows)
    table('predictions','id halfwindow x y u v',z)
    table('subregions','halfwindow id method dx dy obsx obsy ncc error',samples)
if __name__=='__main__':
    table('reverse','id radius x y u v minV p05V medianV minR p05R medianR',list(reg()))
