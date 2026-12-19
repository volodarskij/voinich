"""Centred normalized cross-correlation over full lettering area of f116v, after surveying the images."""
from cross import photos,write,np
import math
DEFS={
 'Yale':([(877,476),(1122,461),(1687,441)],(580,265,2270,620)),
 'RIT':([(2995,1173),(3462,1162),(4541,1178)],(2350,875,5650,1420))}
def ncc(image,kernels):
    # Equivalents of zero-centred normalized matching and integral images.
    a=image.astype(float);r,c=a.shape
    h,w=kernels[0].shape
    i,j=r-h+1,c-w+1
    def accum(t):
        m=np.pad(t.cumsum(0).cumsum(1),((1,0),(1,0)))
        return m[h:,w:]+m[:i,:j]-m[:i,w:]-m[h:,:j]
    dev=np.sqrt(np.maximum(accum(a*a)-accum(a)**2/(h*w),1e-8))
    # No wrap-around contributes to the valid region of circular cross-correlation.
    s=(math.ceil(r/60)*60,math.ceil(c/60)*60)
    xa=np.fft.rfft2(a,s=s,axes=(0,1))
    for k in kernels:
        d=k.astype(float)-k.mean();d=d/np.sqrt((d*d).sum())
        xk=np.fft.rfft2(d,s=s,axes=(0,1))
        corr=np.fft.irfft2(xa*np.conjugate(xk),s=s,axes=(0,1))[:i,:j]/dev
        for y,x in [(15,34),(i//2,j//2),(i-1,j-1)]:
            v=a[y:y+h,x:x+w]
            if v.std()>0:
                assert abs(np.corrcoef(k.flatten(),v.flatten())[0,1]-corr[y,x])<1e-7
        yield corr
def run():
    out=[];high=[]
    for src,s,xy,photo in photos():
        centres,(x0,y0,x1,y1)=DEFS['Yale' if src=='Yale' else 'RIT']
        dx,dy=round(48*s),round(30*s)
        w,h=dx*2+1,dy*2+1
        raw=photo[y0-dy:y1+dy+1,x0-dx:x1+dx+1]
        A,BB=[photo[y-dy:y+dy+1,x-dx:x+dx+1] for x,y in centres[:2]]
        a,b,ar,br=ncc(raw,[A,BB,A[:,::-1],BB[:,::-1]])
        for i,k in enumerate([a,b]):
            x,y=centres[i]
            assert abs(k[y-y0,x-x0]-1)<1e-6
        for name,sc,goal in [('AB',(a+b)/2,2),('rev',(ar+br)/2,2),('A',a,2),('B',b,2),('AtoB',a,1),('BtoA',b,0)]:
            target=centres[goal]
            k=round(s*15)
            cx=target[0]-x0;cy=target[1]-y0
            sl=sc[cy-k:cy+k+1,cx-k:cx+k+1]
            jj,ii=np.unravel_index(sl.argmax(),sl.shape)
            tx=target[0]+ii-k;ty=target[1]+jj-k;corr=sl[jj,ii]
            grid=sc.copy()
            def drop(x,y):
                grid[max(0,y-y0-h+1):y-y0+h,max(0,x-x0-w+1):x-x0+w]=-np.inf
            for x,y in centres:drop(x,y)
            rank=1
            for n in range(1,501):
                l,m=np.unravel_index(grid.argmax(),grid.shape)
                p=x0+m;q=y0+l;u=grid[l,m]
                if n==1:alt=(p,q,u)
                if n<=5:high.append((src,name,n,p,q,u))
                if u>=corr:rank+=1
                elif n>=5:break
                drop(p,q)
            out.append((src,name,w,h,*target,tx,ty,corr,*alt,rank))
    write('ligature.tsv','source method w h x0 y0 x y ncc other_x other_y other_ncc rank',out)
    write('ligature_alternatives.tsv','source method rank x y ncc',high)
if __name__=='__main__':run()
