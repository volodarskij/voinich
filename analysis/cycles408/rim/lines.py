from radial import *
# Refine broad arcs using the distance to the centre as a second free parameter.
# A straight line of fixed direction alpha and offset d has:
#   r*sin(theta-alpha)=d, so theta(r)=alpha+asin(d/r).
def grid(g,rmin=592,rmax=991,offmax=240):
    geom=sector_model(0)
    t=np.arange(7200)/20
    r=np.linspace(rmin,rmax,120)
    p=sample(g,*polar(t[None,:],r[:,None],geom))
    s=(p*2+np.roll(p,1,1)+np.roll(p,-1,1))*.25
    d=(np.roll(s,6,1)+np.roll(s,-6,1))*.5-s
    d=np.clip(d,-15,28)
    results=[];offsets=[]
    sample0=800.
    for offset in range(-offmax,offmax+1,3):
        q=20*np.rad2deg(np.arcsin(offset/r)-np.arcsin(offset/sample0))
        v=np.vstack([np.roll(z,-int(j)) for z,j in zip(d,np.rint(q))])
        chunks=v.reshape(8,15,-1).mean(1)
        res=(chunks.sum(0)-chunks.min(0)-chunks.max(0))/6
        results.append(res);offsets.append(offset)
    ix=np.argmax(results,0)
    return t,np.max(results,0),np.array(offsets)[ix]
def direction(angle,d,r,at=800.):
    return angle+np.rad2deg(np.arcsin(d/r)-np.arcsin(d/at))
def main():
    g=photo()[:,:,1]
    result=[]
    for lo,hi in ((592,991),(554,987),(626,972)):
        t,v,disp=grid(g,lo,hi)
        idx=seeds(t,v,n=24,dist=10)
        for j,i in enumerate(idx,1):
            result.append([lo,hi,j,t[i],v[i],disp[i],*[direction(t[i],disp[i],d) for d in (580.,1010.,1178.)]])
        print(lo,' '.join('%.2f/%.1f'%(t[i],v[i]) for i in idx[:15]),flush=True)
    table('tilted','first last rank angle contrast offset inner outer projected',result)
if __name__=='__main__':main()
