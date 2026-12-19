from pathlib import Path
import sys,ctypes,subprocess,os,hashlib
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,write,B
Q=H/'cache'
S=Q/'pixels.so'
def build():
    if S.exists() and S.stat().st_mtime>(H/'pixels.cpp').stat().st_mtime:return
    Q.mkdir(parents=True,exist_ok=True)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-fPIC','-shared',str(H/'pixels.cpp'),'-o',str(S)],check=True)
build()
lib=ctypes.CDLL(str(S))
iv=ctypes.c_int;p=ctypes.c_void_p
lib.contrast.argtypes=[p,iv,iv,iv,iv,p]
lib.objects.argtypes=[p,iv,iv,iv,p,iv]
NR=8;NA=32
names='x y rad mass mean peak x0 y0 x1 y1 major minor axis perimeter'.split()
I=len(names)
LEN=I+NA*NR
images={int(r['image'])-1006000:r for r in read('images.tsv')}
pilot=[187,192]
def table(s,*args):return write('find/'+s+'.tsv',*args)
def rows(s):return read('find/'+s+'.tsv')
def field(page,win=23,blur=1):
    r=images[page];path=B/r['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
    with Image.open(path) as im:
        a=np.asarray(im.getchannel('G'),dtype=np.uint8,order='C')
    h,w=a.shape
    assert (w,h)==(int(r['width']),int(r['height']))
    out=np.empty_like(a,dtype='int16')
    assert lib.contrast(a.ctypes.data,w,h,win,blur,out.ctypes.data)==h*w
    return out
def objects(img,cut):
    h,w=img.shape;cap=32768
    while cap<(1<<20):
        out=np.empty((cap,LEN),dtype='float32')
        n=lib.objects(img.ctypes.data,w,h,int(cut),out.ctypes.data,cap)
        if n>=0:return out[:n]
        cap*=2
    raise MemoryError('cap')
P=read('anchors/pointers.tsv')
where={r['locus']+'.'+r['group'] if not r['locus'].startswith('f66') else r['locus']:r for r in P}
def targets():
    for k in (14,16,17):
        for j in range(4):yield 'f57v.3.'+str(k+j*17)
    yield from ('f57v.4.26','f57v.5.18','f66r.37','f66r.38','f66r.42')
def pilot_refs(page):
    return [s for s in targets() if int(where[s]['image'])==page]
def relative(a,r):
    x,y=a[:,0]-float(r['x']),a[:,1]-float(r['y'])
    t=np.deg2rad(float(r['angle']))
    u=x*np.cos(t)-y*np.sin(t);v=y*np.cos(t)+x*np.sin(t)
    return u,v,np.hypot(u,v)
def candidates(a,addr):
    r=where[addr];u,v,d=relative(a,r)
    near=np.nonzero((abs(u)<float(r['width'])/2)&(abs(v)<float(r['height'])/2))[0]
    return near[np.argsort(-a[near,3])]
if __name__=='__main__':
    import time
    for page in pilot:
        st=time.monotonic();im=field(page)
        report={addr:[] for addr in pilot_refs(page)}
        for cut in (6,9,12,16,22,32,45,65):
            a=objects(im,cut)
            for s in report:
                ix=candidates(a,s)
                report[s].append('/'.join(f'{a[i,2]:.0f},{a[i,3]/10:.0f}' for i in ix[:2]) or '·')
            print(page,cut,len(a),'%.2f'%(time.monotonic()-st),flush=True)
        for k,r in report.items():print(k.ljust(11),*(s.ljust(10) for s in r))
lib.surrounding.argtypes=[p,iv,iv,p,iv,p]
def surrounding(img,a):
    h,w=img.shape
    out=np.empty_like(a)
    assert a.flags['C_CONTIGUOUS']
    assert lib.surrounding(img.ctypes.data,w,h,a.ctypes.data,len(a),out.ctypes.data)==len(a)
    return out
