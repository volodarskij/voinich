from pathlib import Path
import numpy as np
from PIL import Image
import sys,hashlib,csv
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
sys.path.insert(0,str(H.parent/'anchors'))
from core import read,write,B
from circles57 import xy,basis,robust,sample,box
def f6(x):return round(float(x),6) if isinstance(x,(float,np.floating)) else x
def table(s,fields,data):write('rim/'+s+'.tsv',fields,([f6(x) for x in r] for r in data))
def rows(s):return read('rim/'+s+'.tsv')
def photo(id=194):
    r=next(z for z in read('images.tsv') if int(z['image'])==1006000+id)
    assert hashlib.sha256((B/r['path']).read_bytes()).hexdigest()==r['sha256']
    with Image.open(B/r['path']) as im:return np.asarray(im)
C=np.array([3677.,1480.])
def radial(im,g=C,span=(70,1250),ndiv=5760):
    t=np.arange(ndiv)*360/ndiv
    dist=np.arange(*span)
    p=sample(im,*xy(t[None,:],dist[:,None],g))
    return t,dist,p
def search(im,g=C,pos=(100,1230)):
    t,d,a=radial(im,g=g,span=pos,ndiv=2880)
    z=(np.roll(a,5,0)+np.roll(a,-5,0))/2-a
    z=np.clip(z,-8,24)
    score=np.mean(z,1)
    smooth=(np.roll(score,-1)+score*2+np.roll(score,1))/4
    peak=(smooth>=np.roll(smooth,1))&(smooth>np.roll(smooth,-1))
    peak[:5]=peak[-5:]=False
    idx=np.flatnonzero(peak)
    print(g,[(int(d[i]),round(float(smooth[i]),2)) for i in sorted(idx,key=lambda i:-smooth[i])[:18]])
    return t,d,z
def best(a,b,base):
    p,q=radial_part(a,b)
    dark=(np.roll(p,5,0)+np.roll(p,-5,0))*.5-p
    score=np.clip(dark,-9,24).reshape(len(q),180,-1).mean(-1)
    score=(2*score+np.roll(score,-1,1)+np.roll(score,1,1))*.25
    idx=(score[6:-6]).argmax(0)+6
    peaks=q[idx];strength=score[idx,np.arange(180)]
    theta=np.arange(1,360,2)-.5/16
    beta,err=robust(theta,peaks,strength,base)
    return theta,peaks,strength,err,beta
def radial_part(a,base):
    t,r,p=radial(a,g=C,span=(base-31,base+32))
    return p,r
def main():
    a=photo()[:,:,1]
    samples=[];fits=[]
    for r in (1010,1041,1157,1193):
        th,p,s,e,b=best(a,r,r)
        fits.append([r,b[0],*(C+b[1:3]),*b[3:],np.median(abs(e)),sum(abs(e)<=4),sum(abs(e)<=8)])
        samples.extend(zip([r]*len(p),th,p,s,e))
        print(r,np.round(fits[-1],2))
    table('radii','base angle radius contrast error',samples)
    table('circles','base radius x y cos2 sin2 median within4 within8',fits)
def model(ix=(2,3)):
    b=rows('circles')
    vals=np.array([[float(b[i][c]) for c in ('radius','x','y','cos2','sin2')] for i in ix])
    r,x,y,c,d=vals.T;u=np.median(c/r);v=np.median(d/r)
    return np.array([np.median(x),np.median(y)]),np.array([[1+u,v],[v,1-u]])
def polar(t,r,geom=None):
    if geom is None:geom=model()
    cen,m=geom;w=np.linalg.inv(m)
    x,y=xy(t,r,np.zeros(2))
    return cen[0]+w[0,0]*x+w[0,1]*y,cen[1]+w[1,0]*x+w[1,1]*y
def degrees(x,y,geom=None):
    if geom is None:geom=model()
    c,m=geom
    a,b=x-c[0],y-c[1]
    u,v=m[0,0]*a+m[0,1]*b,m[1,0]*a+m[1,1]*b
    return np.rad2deg(np.arctan2(u,-v))%360,np.hypot(u,v)
if __name__=='__main__':main()
