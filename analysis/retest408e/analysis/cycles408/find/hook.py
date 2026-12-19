from order import *
from PIL import Image
import numpy as np
from itertools import product
rings=[4,12,17,21,29,34,38,46,51,55,63,68]
refs=['f57v.3.'+str(k) for k in rings]+['f57v.4.26','f66r.38','f66r.42','f66r.44','f8v.13','f3v.9','f89r1.19','f85r2.5']
centers=[(106,98),(85,117),(104,144),(95,123),(73,131),
         (103,107),(101,117),(87,124),(92,125),(80,151),
         (94,142),(97,117),(91,124),(118,121),(103,126),
         (102,145),(108,122),(116,114),(108,119),(111,152)]
# coordinates in the 242-square CSS windows, shown at 2.4x.
from collections import defaultdict
def fields():
    box={r['locus']+'.'+r['group'] if not r['locus'].startswith('f66') else r['locus']:r for r in read('anchors/pointers.tsv')}
    aux={'f8v.13':(91,701,2770,0),'f3v.9':(81,1654,1182,0),'f89r1.19':(233,4320,2297,0),'f85r2.5':(229,1969,1087,0)}
    files={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    cache={}
    for i,(name,(u,v)) in enumerate(zip(refs,centers),1):
        if name in aux:p,x,y,t=aux[name]
        else:
            r=box[name];p=int(r['image']);x,y,t=[float(r[k]) for k in ('x','y','angle')]
        co,si=math.cos(math.radians(t)),math.sin(math.radians(t))
        x+=((u-121)*co+(v-121)*si)/2.4
        y+=((v-121)*co-(u-121)*si)/2.4
        if p not in cache:
            with Image.open(files[p]) as im:cache[p]=np.asarray(im.getchannel('G'))
        x0,y0=round(x)-120,round(y)-120
        a=cache[p][y0:y0+240,x0:x0+240].astype(float)
        assert a.shape==(240,240)
        b=np.pad(a,1,mode='edge')
        a=sum(b[q:q+240,r:r+240] for q,r in product(range(3),range(3)))/9
        yield i,name,p,x,y,t,co,si,x0,y0,a
def sample(im,x,y):
    i=x.astype(int);j=y.astype(int)
    a=x-i;b=y-j
    assert min(i.min(),j.min())>=0 and max(i.max(),j.max())<239
    return (1-b)*(im[j,i]*(1-a)+im[j,i+1]*a)+b*(im[j+1,i]*(1-a)+im[j+1,i+1]*a)
params=np.array(list(product(range(0,31,6),range(12,37,4),(7,9,12,15,18,21),(7,10,13,16,20))))
cx,cy,w,h=params.T
phi=np.pi*(np.arange(25)+.5)/25
k,l=np.cos(phi),-np.sin(phi)
def measure(row):
    i,name,p,x,y,t,co,si,x0,y0,im=row
    result=[]
    for dx,dy in product((0,-3,3),repeat=2):
        def val(delta):
            u=cx[:,None]+dx+(w[:,None]+delta)*k
            v=dy-cy[:,None]+(h[:,None]+delta)*l
            return sample(im,(x-.5-x0)+co*u+si*v,(y-.5-y0)+co*v-si*u)
        d=((val(6)+val(-6))*.5-val(0)).reshape(-1,5,5).mean(-1)
        score=np.sort(d,axis=1)[:,:4].mean(1)
        for tag,keep in [('full',np.ones(len(score),bool)),('short',cy+h<=40)]:
            j=np.where(keep,score,-1e6).argmax()
            result.append([i,name,tag,dx,dy,p,x,y,t,score[j],*params[j],*d[j]])
    return result
def run():
    data=[];out=[]
    for z in fields():
        v=measure(z);data.extend(v)
        rec=[*v[0][:2]]
        for k in ['full','short']:
            s=[r[9] for r in v if r[2]==k]
            rec+=[s[0],min(s),np.median(s),max(s)]
        out.append(rec)
        print(*rec[:2],*[round(t,1) for t in rec[2:]])
    def f(rows):return [[round(float(v),6) if isinstance(v,(np.floating,float)) else v for v in r] for r in rows]
    table('hook','id name family dx dy page x y angle score u h rx ry d1 d2 d3 d4 d5',f(data))
    table('hook_summary','id name full min med max short smin smed smax',f(out))
if __name__=='__main__':run()
