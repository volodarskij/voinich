"""Register recto to verso numerically for two disputed non-EVA marks.

No bitmap is exported. x,y refer to the unmodified Yale scans. The internal
recto coordinate u increases from the right; restore x = recto.width-1-u.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import csv,hashlib
from traces import BOXES,trace

H=Path(__file__).resolve().parent
def table(name,columns,rows):
    with (H/(name+'.tsv')).open('w',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(columns.split())
        for row in rows:
            w.writerow([round(float(x),6) if isinstance(x,(float,np.floating)) else x for x in row])
def photos(page):
    with (H.parent/'images.tsv').open() as f:
        rows={r['pages']:r for r in csv.DictReader(f,delimiter='\t')}
    def read(side):
        r=rows[page+side];p=H.parent/r['path']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        with Image.open(p) as im:return np.asarray(im.convert('L')).copy()
    return read('v'),read('r')[:,::-1]
def sums(a,n):
    # double precision prefix sums
    z=np.pad(a,((1,0),(1,0))).cumsum(0,dtype=np.float64).cumsum(1)
    return z[n:,n:]+z[:-n,:-n]-z[n:,:-n]-z[:-n,n:]
def box(a,r):
    n=2*r+1
    return (sums(np.pad(a,r,mode='edge'),n)/(n*n)).astype(np.float32)
def field(a):
    diff=box(a,12)-box(a,2)
    return np.tanh(diff/5.)
def corr(a,b):
    # Search b (square) with a (smaller square), normalized cross-correlation.
    n=a.shape[0]
    a=a-a.mean(dtype=np.float64)
    shape=b.shape
    dot=np.fft.irfft2(np.fft.rfft2(b)*np.conj(np.fft.rfft2(a,s=shape,axes=(0,1))),s=shape,axes=(0,1))
    v=sums(b*b,n)-sums(b,n)**2/(n*n)
    return dot[:len(v),:len(v)]/np.sqrt((a*a).sum()*np.maximum(v,1e-10))
def square(arr,x,y,r):
    assert x-r>=0 and y-r>=0
    z=arr[y-r:y+r,x-r:x+r]
    assert z.shape==(r*2,r*2)
    return z
def small(a,k):
    n=len(a)//k
    return a.reshape(n,k,n,k).mean((1,3))
def matches(v,r,x,y,dx=0,dy=0,h=80,reach=32,k=1):
    a=square(v,x,y,h)
    b=square(r,x+dx,y+dy,h+reach)
    return corr(a,b) if k==1 else corr(small(a,k),small(b,k))
def peak(c,step=1):
    j,i=np.unravel_index(c.argmax(),c.shape)
    h=len(c)//2
    return int(i-h)*step,int(j-h)*step,float(c[j,i])

EXCLUDE={}
def grid(page):
    boxes=EXCLUDE.get(page,[BOXES[page]])
    for j,y in enumerate(range(400,3340,160)):
        for i,x in enumerate(range(400,2460,160)):
            if not all(x+80 < x0-48 or x-80 > x1+48 or y+80<y0-48 or y-80>y1+48 for x0,y0,x1,y1 in boxes):continue
            yield x,y,(i+j)%2
def coarse(page,v,r):
    peaks=[]
    for x,y,test in grid(page):
        if test:continue
        c=matches(v,r,x,y,h=80,reach=296,k=4)
        peaks.append([x,y,*peak(c,4)])
    return np.array(peaks)
if __name__=='__main__' and __import__('sys').argv[1:]==['coarse']:
    for page in BOXES:
        v,r=photos(page)
        z=coarse(page,field(v),field(r))
        table('rough_'+page,'x y dx dy peak',z)
        print(page,len(z),np.median(z,axis=0))
        print(z[np.argsort(-z[:,4])[:6]])


def features(xy):
    x,y=((xy-1500)/1000).T
    return np.stack((x,y,x*0+1,x*x,x*y,y*y),-1)
def consensus(z):
    X=features(z[:,:2])[:,:3]
    rng=np.random.default_rng(600408)
    triples=rng.uniform(size=(8192,len(z))).argsort(axis=1)[:,:3]
    m=triples[abs(np.linalg.det(X[triples]))>.12]
    beta=np.linalg.solve(X[m],z[m,2:4])
    err=np.linalg.norm(X@beta-z[:,2:4],axis=2)
    i=np.sum(err<8,axis=1).argmax()
    ok=err[i]<9
    return np.vstack((np.linalg.lstsq(X[ok],z[ok,2:4],rcond=None)[0],np.zeros((3,2)))),ok.sum()
def more(v,r,page,beta):
    # Refine peaks on training squares. Robust fit to the small displacement.
    rows=[]
    for x,y,test in grid(page):
        if test:continue
        d=features(np.array([x,y]))@beta
        u,w=np.round(d).astype(int)
        c=matches(v,r,x,y,u,w,reach=24)
        dx,dy,val=peak(c)
        rows.append([x,y,u+dx,w+dy,val,c[24,24]])
    return np.array(rows)
def refine(z,seed,center):
    X=features(z[:,:2]);Y=z[:,2:4]
    delta=np.linalg.norm(z[:,:2]-center,axis=1)/900
    weights=np.exp(-delta**2/2)*np.minimum(.28,np.maximum(0,z[:,4]-.065))
    b=seed
    penalty=np.diag([.01,.01,0,.06,.06,.06])
    for radius in [10.,8.,6.,5.,4.]:
        e=np.linalg.norm(Y-X@b,axis=1)
        w=weights/(1+(e/radius)**4)
        b=np.linalg.solve(penalty+(X.T*w)@X,(X.T*w)@Y + penalty@seed)
    return b, np.sum(e<6)
def center_of(page):
    return np.array(BOXES[page],float).reshape(2,2).mean(0)

def fit(v,r,page):
    z=coarse(page,v,r)
    table('rough_'+page,'x y dx dy peak',z)
    seed,n=consensus(z)
    center=center_of(page)
    report=[]
    for step in (0,1,2):
        report.append((page,step,int(n),*center,*(features(center)@seed),*seed.ravel()))
        if step==2:break
        z=more(v,r,page,seed)
        table(f'train{step}_{page}','x y dx dy peak at_seed',z)
        seed,n=refine(z,seed,center)
    return seed,report

def warp_xy(x,y,beta):
    u=(x-1500)/1000;v=(y-1500)/1000
    return tuple(base+b[0]*u+b[1]*v+b[2]+b[3]*u*u+b[4]*u*v+b[5]*v*v for base,b in zip((x,y),beta.T))
def sample(im,x,y):
    i,j=x.astype(int),y.astype(int)
    a=x-i;b=y-j
    assert min(i.min(),j.min())>=0 and i.max()<im.shape[1]-1 and j.max()<im.shape[0]-1
    return (((1-a)*im[j,i]+a*im[j,i+1])*(1-b)+((1-a)*im[j+1,i]+a*im[j+1,i+1])*b).astype(np.float32)
def assess(v,r,page,beta):
    center=center_of(page);h=80;reach=90
    j,i=np.mgrid[-(h+reach):h+reach,-(h+reach):h+reach]
    u,w=np.meshgrid(np.arange(-reach,reach+1),np.arange(-reach,reach+1))
    shifts=(np.hypot(u,w)>=24)&(np.hypot(u,w)<=90)&(w%6==0)&(u%6==0)
    reports=[];arrays=[];local=[]
    for x,y,test in grid(page):
        if not test:continue
        if x-reach-h+((features(np.array([x,y]))@beta)[0])<16: continue
        a=square(v,x,y,h)
        b=sample(r,*warp_xy(x+i,y+j,beta))
        c=corr(a,b)
        assert np.isfinite(c).all()
        d=np.linalg.norm(np.array([x,y])-center)
        g=c[reach,reach]
        dx,dy,score=peak(c[reach-16:reach+17,reach-16:reach+17])
        ctl=c[shifts]
        reports.append([page,x,y,d,g,*[np.quantile(ctl,z) for z in (.5,.95)],ctl.max(),(ctl>=g).sum(),dx,dy,score])
        arrays.append(np.r_[g,ctl]);local.append(d)
    top=[]
    arr=np.array(arrays)
    for radius in [None,900,650,450]:
        t=arr if radius is None else arr[np.array(local)<radius]
        if not len(t):continue
        vals=t.mean(0)
        g=vals[0];ctl=vals[1:]
        top.append([page,radius or 'all',len(t),g,np.quantile(ctl,.95),ctl.max(),(ctl>=g).sum(),len(ctl),int((t[:,0]>0).sum())])
    return reports,top
def validation():
    fitlog=[];rows=[];summary=[]
    for page in BOXES:
        v,r=photos(page)
        v,r=field(v),field(r)
        beta,z=fit(v,r,page)
        data,stats=assess(v,r,page,beta)
        fitlog.extend(z);rows.extend(data);summary.extend(stats)
        print(page,z[-1][:7],flush=True)
        for row in stats:print(*[round(float(a),4) if type(a) not in [str,int] else a for a in row])
    table('model','page step inliers x y dx dy ux uy vx vy bx by u2x u2y uvx uvy v2x v2y',fitlog)
    table('held','page x y radius ncc control_med control95 control_max ge dx dy local_best',rows)
    table('local_summary','page radius N ncc control95 control_max ge controls positive',summary)
if __name__=='__main__' and __import__('sys').argv[1:]==[]:
    validation()
