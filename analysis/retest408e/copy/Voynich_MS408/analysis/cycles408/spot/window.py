"""Exhaustive search over position, orientation and scale in a contrast field."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import sys,ctypes,subprocess,math,time,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'find'))
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from regions import field,images,B,read,write
from collections import Counter,defaultdict
def table(name,head,rec):
    def f(x):return round(float(x),6) if isinstance(x,(float,np.floating)) else x
    write('spot/'+name+'.tsv',head,([f(a) for a in v] for v in rec))
def rows(name):return read('spot/'+name+'.tsv')
def from_first(name):return read('find/'+name+'.tsv')
def compile_lib():
    fn=H/'cache'/'peak.so';src=H/'peak.cpp'
    if not fn.is_file() or fn.stat().st_mtime<src.stat().st_mtime:
        fn.parent.mkdir(exist_ok=True,parents=True)
        subprocess.run(['g++','-O3','-Wall','-Wextra','-march=native','-ffp-contract=off','-std=c++17','-fPIC','-shared',str(src),'-o',str(fn)],check=True)
    lib=ctypes.CDLL(str(fn))
    i=ctypes.c_int;p=ctypes.c_void_p;z=ctypes.c_float
    lib.get_peaks.argtypes=[p,i,i,i,i,z,p,i]
    lib.assemble.argtypes=[i,i,i,p,i,p,i,z,p,i]
    lib.conv.argtypes=[p,i,i,i,p,i,p,i,p]
    return lib
lib=compile_lib()
# centres from the pilot contours. Rotation determined by the ring, without
# reference to f66r. No intensity values or orientation of f66r enter the model.
REF={'c':[(2460.82,1993.60,-126.406),(893.56,1079.56,-294.656)],
     'Y':[(2328.27,783.11,-42),(2417.13,2066.40,-131.406),(1185.20,2193.29,-216.375),(920.85,1016.60,-298.906)]}
TARGETS={187:[(2252,717,2328,783),(2461,1994,2417,2066),(1250,2237,1185,2193),(894,1080,921,1017)],192:[(337,1801,347,1872)]}
def arc(a):return (a+180)%360-180
def normalized(a):
    s=a-a.mean(-1,keepdims=True)
    return s/np.maximum(np.linalg.norm(s,axis=-1,keepdims=True),1.e-10)
def signal(v,adjust='asinh'):
    v=np.maximum(v/8.-2.,0)
    if adjust=='asinh':return np.arcsinh(v/20)
    if adjust=='line':return v/20
    if adjust=='clip':return np.minimum(v/20,1.5)
    if adjust=='sqrt':return np.sqrt(v/20)
    raise ValueError(adjust)
def boxmean(img,h):
    # integer odd or even side, indexed by upper left
    m=np.empty((img.shape[0]+1,img.shape[1]+1),dtype=np.int32);m[0,:]=0;m[:,0]=0
    np.cumsum(img,axis=1,dtype=np.int32,out=m[1:,1:])
    m[1:,1:].cumsum(axis=0,out=m[1:,1:])
    b=m[h:,h:]-m[h:,:-h]-m[:-h,h:]+m[:-h,:-h]
    return b.astype('float32')/(h*h)
def sample(img,x,y):
    i,j=x.astype('int32'),y.astype('int32')
    a=x-i;b=y-j
    return (img[j,i]*(1-a)+img[j,i+1]*a)*(1-b)+(img[j+1,i]*(1-a)+img[j+1,i+1]*a)*b
def kernel(src,sx,sy,group,angles,parity,side=5,adjust='asinh',omit=-1):
    co=np.cos(np.deg2rad(angles[:,None]));si=np.sin(np.deg2rad(angles[:,None]))
    # Apply the requested reading transform, then mirror if desired.
    a=parity*(co*sx-si*sy);b=si*sx+co*sy
    arr=[]
    for j,(x,y,t) in enumerate(REF[group]):
        if j==omit:continue
        c,s=np.cos(np.deg2rad(t)),np.sin(np.deg2rad(t))
        v=sample(src,x-(side-1)/2+c*a+s*b,y-(side-1)/2+c*b-s*a)
        arr.append(normalized(signal(v,adjust)))
    return normalized(np.mean(arr,0))
def peaks(z,groups,T,limit):
    assert z.flags.c_contiguous and z.dtype==np.float32
    cap=max(256,int(z.size*.0008))
    while cap<z.size*2+512:
        buf=np.empty((cap,5),'f')
        n=lib.get_peaks(z.ctypes.data,*z.shape[:2],groups,T,limit,buf.ctypes.data,cap)
        if n>=0:return buf[:n].copy()
        cap*=2
    raise MemoryError(z.shape)
def combine(shape,mir,a,b,limit=.40):
    assert a.flags.c_contiguous and b.flags.c_contiguous and a.dtype==b.dtype==np.float32
    cap=max(256,len(a)*2)
    while cap<(1<<25):
        buf=np.empty((cap,9),'f')
        n=lib.assemble(shape[1],shape[0],mir,a.ctypes.data,len(a),b.ctypes.data,len(b),limit,buf.ctypes.data,cap)
        if n>=0:
            s=buf[:n]
            return np.ascontiguousarray(np.hstack((s[:,0:1],s[:,3:],a[s[:,1].astype(int)],b[s[:,2].astype(int)])))
        cap*=2
    raise MemoryError(shape)
def unique(p,r=18,top=150,level=0):
    # Columns 7,8 and 12,13 of a pair are the two centres, in native pixels.
    if len(p)==0:return p
    idx=np.argsort(-p[:,0],kind='stable')
    keep=[];seen=defaultdict(list)
    for i in idx:
        v=p[i];x,y,u,b=map(float,v[[7,8,12,13]])
        if v[0]<level:break
        ix=int(x//r);iy=int(y//r)
        ok=True
        for a1 in range(ix-1,ix+2):
            for b1 in range(iy-1,iy+2):
                for a2,b2,u2,v2 in seen.get((a1,b1),()):
                    if (x-a2)**2+(y-b2)**2<r*r and (u-u2)**2+(b-v2)**2<r*r:ok=False;break
                if not ok:break
            if not ok:break
        if ok:
            keep.append(i);seen[ix,iy].append((x,y,u,b))
            if len(keep)>=top:break
    return p[keep]
PCOLS='score down separation unit error tilt angle cx cy ct cs cr yx yy yt ys yr'
class Detector:
    def __init__(self,radius=30,step=5,angles=24,scales=(.82,1.,1.22),mirror=True,mode='asinh',floor=.42,overlap=6,drop=None):
        self.radius=radius;self.step=step;self.angles=angles;self.scales=scales;self.mode=mode;self.floor=floor
        self.groups=4 if mirror else 2
        self.kernels=[]
        src=boxmean(field(187),step)
        for a in scales:
            r=int(math.floor(radius*a/step+1e-8))
            y,x=np.mgrid[-r:r+1,-r:r+1];mask=np.nonzero(np.hypot(y,x)<=radius*a/step+.001)
            u=x[mask]*step/a;v=y[mask]*step/a
            sizes=[kernel(src,u,v,g,np.arange(angles)*360/angles,-1 if m else 1,step,mode,(drop or {}).get(g,-1))
                   for m in range(self.groups//2) for g in ('c','Y')]
            h=np.array(np.vstack(sizes).T,order='C',dtype='float32')
            self.kernels.append((a,r,mask,h))
    def pool(self,img):
        d=self.step;h,w=[j//d for j in img.shape]
        tiles=img[:h*d,:w*d].reshape(h,d,w,d)
        v=tiles.sum((1,3),dtype='int32').astype('float32')/float(d*d)
        return signal(v,self.mode)
    def scan(self,img):
        a=self.pool(img)
        h,w=a.shape;T=self.angles;d=self.step
        result=[]
        for scale,r,mask,k in self.kernels:
            side=2*r+1
            q=np.pad(a,r)
            offset=np.array(mask[0]*q.shape[1]+mask[1],dtype=np.int32,order='C')
            # Blocks overlap by two rows to make peak finding identical at seams.
            for lo in range(0,h-2,52):
                stop=min(lo+54,h)
                z=np.empty((stop-lo,w,k.shape[1]),'f')
                assert q.flags.c_contiguous and q.dtype==np.float32
                ok=lib.conv(q[lo:].ctypes.data,stop-lo,w,q.shape[1],offset.ctypes.data,len(offset),k.ctypes.data,k.shape[1],z.ctypes.data)
                if not ok:raise ValueError('unsupported channel count')
                pk=peaks(z,self.groups,T,self.floor)
                if len(pk):
                    pk[:,1]+=lo
                    pk[:,:2]=pk[:,:2]*d+(d-1)*.5
                    pk[:,3]*=360/T
                    out=np.empty((len(pk),6),'f')
                    out[:,:2]=pk[:,:2];out[:,2]=pk[:,3];out[:,3]=scale;out[:,4]=pk[:,4];out[:,5]=pk[:,2]
                    result.append(out)
        return np.vstack(result) if result else np.empty((0,6),'f')
    def find(self,img,limit=.42,top=150):
        t=self.scan(img)
        a=[np.ascontiguousarray(t[t[:,5]==i,:5]) for i in range(self.groups)]
        groups=[combine(img.shape,j,a[2*j],a[2*j+1],limit) for j in range(self.groups//2)]
        return [unique(g,top=top) for g in groups],a,[len(q) for q in groups]
def locate(p,first,last,down=None,limit=15):
    near=np.hypot(p[:,7]-first[0],p[:,8]-first[1])<limit
    near&=np.hypot(p[:,12]-last[0],p[:,13]-last[1])<limit
    if down is not None:near&=p[:,1]==down
    idx=np.flatnonzero(near)
    return (idx[0]+1,p[idx[0],0]) if len(idx) else (0,0.)
def test(pages=(187,192),**param):
    net=Detector(**param)
    for page in pages:
        im=field(page)
        now=time.monotonic()
        g,v,count=net.find(im,top=500,limit=.43)
        print(page,'peak counts',list(map(len,v)),count,'elapsed',round(time.monotonic()-now,2))
        for i,k in enumerate(g):
            print('best',i,np.round(k[:3,0],4))
            if not i:
                for x,y,u,b in TARGETS[page]:
                    rank,sc=locate(k,(x,y),(u,b),page==192)
                    print(x,'place',rank,'score',round(float(sc),4),np.round(k[rank-1,7:],1) if rank else None)
if __name__=='__main__':test()
