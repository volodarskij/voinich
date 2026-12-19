from geometry import *
def sector_model(k=0):
    return model((0,)) if k==0 else model((2,3)) if k==1 else (C,np.eye(2))
def score(im,k=0):
    gs=sector_model(k)
    t=np.arange(7200)/20
    r=np.arange(586,985,3)
    v=sample(im,*polar(t[None,:],r[:,None],gs))
    axis=(np.roll(v,-1,1)+np.roll(v,1,1)+2*v)*.25
    d=(np.roll(axis,6,1)+np.roll(axis,-6,1))*.5-axis
    d=np.clip(d,-15,28)
    z=np.stack([q.mean(0) for q in np.array_split(d,8)])
    opts=[]
    for shift in range(-48,49):
        shifts=np.rint(np.linspace(-.5,.5,8)*shift).astype(int)
        x=np.stack([np.roll(a,-s) for a,s in zip(z,shifts)])
        strength=np.sort(x,axis=0)[1:7].mean(0)
        opts.append((strength,x))
    a=np.stack([s[0] for s in opts]);q=a.argmax(0);i=np.arange(len(t));vals=a[q,i]
    part=np.stack([s[1] for s in opts])[q,:,i]
    return t,vals,(q-48)/20,part
def seeds(t,v,n=24,dist=7.5):
    out=[]
    for ix in np.argsort(-v,kind='stable'):
        if len(out)==n:break
        if all(abs((t[ix]-t[j]+180)%360-180)>dist for j in out):out.append(ix)
    return out
def main():
    g=photo()[:,:,1]
    result=[];profiles=[]
    for k in range(3):
        t,v,sl,parts=score(g,k)
        idx=seeds(t,v)
        for j,i in enumerate(idx,1):
            result.append([k,j,t[i],v[i],sl[i],t[i]-sl[i]/2,t[i]+sl[i]/2,*parts[i]])
        profiles.extend(zip([k]*len(t),t,v,sl))
        print(k,' '.join('%.2f/%.1f'%(t[i],v[i]) for i in idx[:16]))
    table('rays','geom rank angle mean drift inner outer s1 s2 s3 s4 s5 s6 s7 s8',result)
    table('ray_profile','geom angle mean drift',profiles)
if __name__=='__main__':main()
