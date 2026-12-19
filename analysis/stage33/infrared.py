from register import cc
from source import *
from PIL import Image,ImageFilter
import numpy as np
from itertools import product
T=B/'glyph'
link='https://voynichatlas.com/files/msi/voynich-f116v-infrared-940nm-full.jpg'
get(('glyph/ir',link))
def arr(path,s=1.3):
    return np.array(Image.open(path).convert('L').filter(ImageFilter.GaussianBlur(s)),dtype=float)
def source(IR,Y):
    # coordinates local to the Yale IIIF answer
    # Search on a sparse lattice, then refine at native sampling.
    V=Y[145:235,280:710];part=IR[:2000,:2700]
    def trial(s,step,box):
        x,y,X,Z=box
        h,w=V.shape
        J=V[np.ix_(np.arange(0,h,step/s).astype(int),np.arange(0,w,step/s).astype(int))]
        M=cc(part[y:Z:step,x:X:step],J)
        j,i=np.unravel_index(M.argmax(),M.shape)
        return float(M[j,i]),int(x+i*step),int(y+j*step),float(s)
    r,x,y,s=max(trial(z,4,(0,0,2700,2000)) for z in np.arange(1.60,2.31,.025))
    print('coarse',r,x,y,s)
    r,x,y,s=max(trial(z,1,(max(0,x-45),max(0,y-45),x+1100,y+320)) for z in np.arange(s-.025,s+.026,.005))
    print('fine',r,x,y,s)
    # local check anchored to sh,e,e,y
    V=Y[145:235,280:485]
    r,x,y,s=max(trial(z,1,(max(0,x-30),max(0,y-30),x+560,y+320)) for z in np.arange(s-.025,s+.026,.005))
    print('local',r,x,y,s)
    return r,x,y,s
def vec(im,x,y,s,rad,scales):
    a,b=np.mgrid[-rad:rad+1,-rad:rad+1]
    sel=(a*a+b*b)<=rad*rad
    V=[]
    for z,dx,dy in scales:
        v=im[np.rint(y+s*(dy+a[sel]*z)).astype(int),np.rint(x+s*(dx+b[sel]*z)).astype(int)]
        v-=v.mean()
        V.append(v/np.linalg.norm(v))
    return np.array(V)
def grade(IR,I,info):
    r,x,y,s=info
    K=load(T/'key.tsv')
    for radius in (12,14,16):
        Z=defaultdict(list)
        for k in K:
            if k['locus'].startswith('exam'):continue
            base=vec(I[k['card']],24,24,1,radius,[(1,0,0)])[0]
            Z[k['g']].append((k['p'],base))
        def compare(F,p):
            d=[]
            for g in 'ao':
                v=np.mean([v for t,v in Z[g] if t!=p],axis=0)
                d.append(round(float((F@v).max()/np.linalg.norm(v)),4))
            return ('ao'[np.argmax(d)],*d)
        count=Counter()
        for k in K:
            if k['g']=='-':continue
            scales=list(product([.75,.9,1,1.1],range(-4,5),range(-4,5)))
            m=compare(vec(I[k['card']],24,24,1,radius,scales),k['p'])
            if k['locus'].startswith('exam'):
                print('Yale',k['card'],k['g'],m)
                if k['p']=='f116v' and r>=.45:
                    qx=x+s*(int(k['x'])-710);qy=y+s*(int(k['y'])-515)
                    print('IR',k['card'],round(qx,1),round(qy,1),compare(vec(IR,qx,qy,s,radius,scales),k['p']))
            else:count[k['g'],m[0]]+=1
        print('radius',radius,'confusion',count,'balanced',round(np.mean([count[g,g]/sum(count[g,h] for h in 'ao') for g in 'ao']),4))
if __name__=='__main__':
    IR=arr(T/'ir.jpg',2.45)
    Y=arr(T/'f116v.jpg')
    I={f.stem:arr(f) for f in (T/'blind').glob('*.jpg')}
    grade(IR,I,source(IR,Y))
