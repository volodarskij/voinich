"""Estimate correspondence of the two sides using light passing through blue
paint. Use subregions excluded from the fit for the precision diagnostic.
All operations here are numerical, no derivative image is saved.
"""
from chart import *
def summed(q,h,w):
    s=np.zeros((q.shape[0]+1,q.shape[1]+1),'d')
    s[1:,1:]=q.cumsum(0,dtype='d').cumsum(1,dtype='d')
    return s[h:,w:]+s[:-h,:-w]-s[h:,:-w]-s[:-h,w:]
def smooth(q,d):
    a=2*d+1
    return summed(np.pad(q,d,'edge'),a,a)/(a*a)
def ncc(needle,q):
    a=needle-needle.mean()
    z=tuple(max(2**int(np.ceil(np.log2(k))),2) for k in q.shape)
    t=np.fft.rfft2(a,s=z,axes=(0,1))
    s=np.fft.rfft2(q,s=z,axes=(0,1))
    d=summed(q*q,*a.shape)-summed(q,*a.shape)**2/a.size
    raw=np.fft.irfft2(np.conj(t)*s,s=z,axes=(0,1))[:d.shape[0],:d.shape[1]]
    return raw/np.sqrt(np.maximum(d,1e-8)*(a*a).sum())
def locate(a,b,xc,yc,w,dx=0,dy=0,extra=40,step=1):
    template=a[yc-w:yc+w:step,xc-w:xc+w:step]
    v=w+extra
    m=b[yc+dy-v:yc+dy+v:step,xc+dx-v:xc+dx+v:step]
    q=ncc(template,m)
    j,i=np.unravel_index(q.argmax(),q.shape)
    return dx-extra+i*step,dy-extra+j*step,q[j,i]
def input_arrays():
    # Mirror about x=4050 for a starting guess. Array index (960,960)
    # corresponds to (6855,1700) and (1245,1700) respectively.
    a=load(197)[740:2660,5895:7815].astype('d')
    b=load(196)[740:2660,2205:285:-1].astype('d')
    # Raw blue excess in the dark paint, faint blue excess on the opposite side.
    da,db=[x[:,:,2]-x[:,:,0] for x in [a,b]]
    u=np.clip((da+14)/44,0,1);v=np.clip((db+28)/13,-.4,1)
    return a,b,u,v
def run():
    a,b,u,v=input_arrays()
    for k,(x,y) in enumerate([(u,v),(smooth(u,4),smooth(v,4)),(smooth(u,16)-u,smooth(v,16)-v)]):
        dx,dy,s=locate(x,y,960,960,560,extra=220,step=2)
        print(k,dx,dy,s)
        stats=[]
        for X in [640,800,960,1120,1280]:
            for Y in [640,800,960,1120,1280]:
                stats.append((X,Y,*locate(x,y,X,Y,106,dx,dy)))
        print([(i,j,*map(int,[m,n]),round(float(q),2)) for i,j,m,n,q in stats if q>.16])
if __name__=='__main__':run()
