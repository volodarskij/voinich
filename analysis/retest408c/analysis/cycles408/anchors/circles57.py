"""Geometry of unaltered Yale 1006187. Measurements, no resaved images."""
from registration import *
C0=np.array([846*3028/1486-.5,715*3769/1850-.5])
RADII=(509,605,681,786,872,974,1069,1183)
N=180
def xy(theta,r,center=C0):
    a=np.deg2rad(theta)
    return center[0]+np.sin(a)*r,center[1]-np.cos(a)*r
def sector_peaks(v,r):
    # two-degree sectors, estimate radial centre of thin, dark, tangential stroke
    theta=(np.arange(N*24)*360/(N*24)).reshape((N,24))
    dist=np.arange(r-27,r+28,dtype=float)
    a=sample(v,*xy(theta[None,:,:],dist[:,None,None]))
    dark=(np.roll(a,6,0)+np.roll(a,-6,0))/2-a
    # Prefer strokes observed in most of each arc, reduce effect of text.
    s=np.clip(dark,-6,28).mean(2)
    s=(2*s+np.roll(s,1,0)+np.roll(s,-1,0))/4
    idx=s[8:-8].argmax(0)+8
    return theta.mean(1),dist[idx],s[idx,np.arange(N)]
def basis(theta):
    a=np.deg2rad(theta)
    return np.stack((a*0+1,np.sin(a),-np.cos(a),np.cos(2*a),np.sin(2*a)),1)
def robust(theta,peaks,confidence,initial):
    X=basis(theta)
    beta=np.array([initial,0,0,0,0])
    for width in [14,10,7,5,4,3,3,3,3]:
        e=(peaks-X@beta)
        weights=np.clip((confidence-3)/12,.1,1)/(1+(e/width)**4)
        beta=np.linalg.lstsq(X*weights[:,None],peaks*weights,rcond=None)[0]
    return beta,peaks-X@beta
def model(v):
    summary=[];details=[];res=[]
    for r in RADII:
        theta,p,c=sector_peaks(v,r)
        beta,e=robust(theta,p,c,r)
        details.extend(zip([r]*N,theta,p,c,e))
        ctr=C0+beta[1:3]
        summary.append([r,beta[0],*ctr,*beta[3:],np.median(abs(e)),sum(abs(e)<=4),sum(abs(e)<=8)])
        res.append((ctr,beta))
    return summary,details,res
def models():
    with (H/'fitted_circles.tsv').open() as f:
        arr=np.array([z[1:6] for z in list(csv.reader(f,delimiter='\t'))[1:]],float)
    for k,i,j in [('pair',4,6),('all',0,8),('inner',4,5),('outer',5,6)]:
        r,x,y,c,d=arr[i:j].T
        a=np.median(c/r);b=np.median(d/r)
        # With x=sin(theta), y=-cos(theta), the radial projection of
        # this correction is -a cos(2 theta) - b sin(2 theta).
        yield k,np.array([np.median(x),np.median(y)]),np.array([[1+a,b],[b,1-a]])
def run():
    v,_=photos('f57')
    summary,details,res=model(v)
    table('fitted_circles','ring radius cx cy cos2 sin2 median_abs_error within4 within8',summary)
    table('radii','ring degrees measured strength residual',details)
    print(C0)
    for name,c,s in models():print(name,c,s[0])
if __name__=='__main__':run()
