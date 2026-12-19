"""Detect a measured numerical signal in a background field. Does not edit or save photographs."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
from match import *
from concurrent.futures import ProcessPoolExecutor
def init():
    global bank,model,source
    bank=prototype(['c','Y','Q'])
    model=templates(bank,0)
    source=field(192).astype('float32')
N=256
yy,xx=np.mgrid[:N,:N]
A=np.array([337.,1801.]);C=np.array([347.,1872.])
def synthetic(background,theta,kind,mode):
    d=np.deg2rad(theta);u,v=np.cos(d),np.sin(d)
    m=np.array([[u,-v],[v,u]])
    scale=.85 if mode=='scale' else 1.
    amp=.5 if mode=='pale' else 1.
    step=m@(np.array([73.,0.]) if kind=='pR' else np.array([0.,73.]))*scale
    take=(C,A) if mode=='reverse' else (A,C)
    image=background.astype(float)
    centers=[128.-step/2,128.+step/2]
    if mode!='zero':
        for (x,y),(a,b) in zip(take,centers):
            # Inverse transform of sample coordinates in the numerical contrast map.
            i,j=xx-a,yy-b
            p=(u*i+v*j)/scale
            q=(u*j-v*i)/scale
            inside=p*p+q*q<=34**2
            dx,dy=p[inside],q[inside]
            if mode=='mirror':dx=-dx
            sx=x+dx;sy=y+dy
            xi=np.floor(sx).astype(int);yi=np.floor(sy).astype(int)
            tx=sx-xi;ty=sy-yi
            value=(1-ty)*((1-tx)*source[yi,xi]+tx*source[yi,xi+1])+ty*((1-tx)*source[yi+1,xi]+tx*source[yi+1,xi+1])
            image[inside]+=amp*value
    return np.rint(image).astype('int16'),centers
def score(im,centers,kind):
    top=0;ok=0;near=0;valid=0;either=0
    for cut in CUTS:
        a=objects(im,cut)
        a=a[adjust('Y',a)]
        if len(a)<2:continue
        row=np.stack([np.linalg.norm(a[:,:2]-center,axis=1)<12 for center in centers])
        good=row.any(1)
        if all(good):near+=1
        ctx=.4*getscore(a,model)+.6*getscore(surrounding(im,a),model)
        for phys in (False,True):
            for r in getpairs(0,cut,a,ctx,False,128,physical=phys):
                _,_,_,ic,iy,z=r[:6]
                if not phys:
                    if row[0,ic] and row[1,iy]:either=max(either,z)
                    continue
                top=max(top,z)
                if r[0]==kind and row[0,ic] and row[1,iy]:
                    ok=max(ok,z)
                if row[0,ic] and row[1,iy]:valid=max(valid,z)
    return [near,round(float(top),6),round(float(either),6),round(float(valid),6),round(float(ok),6)]
trials=('full','scale','pale','reverse','mirror','zero')
def run(page):
    field0=field(page);h,w=field0.shape
    levels=[];rng=np.random.default_rng(1281192+page)
    for i in range(4):
        x,y=rng.integers(128,w-128),rng.integers(128,h-128)
        base=field0[y-128:y+128,x-128:x+128]
        noise=int(np.sum(base[64:-64,64:-64]>=16*8))
        level='dense' if noise>128**2*.03 else 'light'
        theta=rng.uniform(0,360)
        kind='pR' if i%2==0 else 'pD'
        for method in trials:
            image,truth=synthetic(base,theta,kind,method)
            levels.append([page,i,x,y,round(theta,6),kind,level,noise,method,*score(image,truth,kind)])
    return levels
def summarize(result):
    report=[]
    for level in ('all','light','dense'):
        for method in trials:
            a=[r for r in result if (r[6]==level or level=='all') and r[8]==method];n=len(a)
            if not n:continue
            summary=[level,method,n,sum(r[9]>0 for r in a),sum(r[11]>=.891344 for r in a),
                     sum(r[12]>=.891344 for r in a),sum(r[13]>=.891344 for r in a),sum(r[13]>=.84 for r in a),
                     round(float(np.median([r[13] for r in a])),6),sum(r[10]>=.891344 for r in a)]
            report.append(summary);print(*summary)
    table('sensitivity_summary','background mode n covered any_size either_way exact loose median max_pass',report)
def main():
    pages=np.random.default_rng(57192).choice(sorted(set(images)-set(pilot)),40,replace=False).tolist()
    with ProcessPoolExecutor(4,initializer=init) as p:
        result=[r for group in p.map(run,pages) for r in group]
    table('sensitivity','page id x y angle kind background noise mode cuts maximum any_size either_way located',result)
    summarize(result)
if __name__=='__main__':main()
