"""Public domain illustrations, retrieved via the BSB IIIF catalogue.
Measure only, source files remain intact. No resampling on disk.
"""
from caps import *
from sky import *
from pathlib import Path
import json
from PIL import Image
folder=H.parent/'inputs/BSB'
BKS={
1482:('bsb00054605',8,1150,1600,'4 Inc.c.a. 256','7','6bdd8db0135f4f077a453ec1b3248e10e785e7d1deba9c9bdac446219e24a2b0'),
1485:('bsb00036841',8,1100,1412,'4 Inc.c.a. 430','7','f6ab347eba983f56b014a414a1d0e6356ebf7cb170606d1c448788874b5f4038'),
1494:('bsb00029417',9,1180,1656,'4 Inc.s.a. 1607','1','82dffd4cd96d2564b420162f3652cd021375a1f1eea89c3a5afbf152b6e5e34a'),
1500:('bsb00109776',12,1200,1624,'4 Inc.c.a. 1815','8','b5085cffd0581b3a1e470ab378a87c50ed749f874ad83f45612b6fd686ee4abc')}
P0={1482:(683.,650.,342.,314.,9),1485:(596.,842.,337.,310.,9),1494:(527.,869.,299.,273.,9),1500:(636.,605.,304.,282.,8)}
P1={1482:[(864,840),(620,891),(897,597),(547,508),(509,680),(728,507),(655,526)],
    1485:[(614,575),(612,598),(610,620),(611,644),(605,669),(599,692),(595,717)],
    1494:[(685,1053),(465,1075),(710,825),(420,744),(393,896),(413,836),(515,775)],
    1500:[(810,780),(590,815),(820,557),(512,489),(486,626),(512,571),(624,512)]}
ORDER='TJMSVmL'
# Number given in 0..11 for the segment immediately clockwise from the
# division closest to north. Read directly from the outer symbols.
SIGNS0={1482:2,1485:8,1494:2,1500:2}
def records():
    for year,(id,n,w,h,call,urn,dig) in BKS.items():
        path=folder/(str(year)+'.jpg');f=folder/(id+'.json')
        j=json.loads(f.read_text())
        assert j['license']=='https://creativecommons.org/publicdomain/mark/1.0/'
        assert call in str(j['metadata'])
        img=j['sequences'][0]['canvases'][n-1]
        source=img['images'][0]['resource']['@id'].replace('/full/full/','/full/'+str(w)+',/')
        u='https://www.digitale-sammlungen.de/de/view/'+id+'?page='+str(n)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==dig
        with Image.open(path) as a:assert a.size==(w,h),a.size
        yield [year,call,id,n,w,h,dig,j['@id'],source,u,j['license'],hashlib.sha256(f.read_bytes()).hexdigest()]
def images(y):
    with Image.open(folder/(str(y)+'.jpg')) as im:return np.asarray(im,dtype='float32')[:,:,1]
def detect(y):
    # A rough circle then remeasure the two limits every two degrees.
    g=images(y);x,b,r,s,spread=P0[y]
    t=np.arange(0.,360.,.2);cen=np.array((x,b))
    fits=[];evidence=[]
    for a in (r,s):
        q=np.arange(a-22,a+23,.5)
        w=sample(g,*xy(t[None,:],q[:,None],cen))
        v=np.clip((np.roll(w,-11,0)+np.roll(w,11,0))/2-w,-32,130)
        v=v.reshape(len(q),180,-1).mean(2)
        v=(v*2+np.roll(v,1,0)+np.roll(v,-1,0))/4
        ix=v[12:-12].argmax(0)+12;value=v[ix,np.arange(180)]
        beta,err=robust(t.reshape(180,-1).mean(1),q[ix],value,a)
        fits.append([beta[0],*(cen+beta[1:3]),*beta[3:]])
        evidence.append([y,a,*fits[-1],np.median(abs(err)),int((abs(err)<3).sum())])
    R,X,Y,c,d=np.array(fits).T
    u,v=(c/R).mean(),(d/R).mean()
    geom=np.array([X.mean(),Y.mean()]),np.array([[1+u,v],[v,1-u]])
    # White on either side of the division, dark on the division.
    u=np.arange(-6,6.01,.05)[None,:]+30*np.arange(12)[:,None]
    q=np.linspace(R[1]+3,R[0]-3,25)
    w=sample(g,*polar(u[None,:,:],q[:,None,None],geom))
    v=np.clip((np.roll(w,24,2)+np.roll(w,-24,2))/2-w,-55,156)
    v=(v*2+np.roll(v,1,2)+np.roll(v,-1,2))/4
    merit=np.sort(v,0)[3:-3].mean(0)
    ix=merit[:,24:-24].argmax(1)+24
    ts=u[np.arange(12),ix];val=merit[np.arange(12),ix]
    return geom,evidence,ts,val
def pairs(yr):
    geom,evidence,ts,val=detect(yr)
    g=geom
    tooth=[(SIGNS0[yr]-i)%12 for i in range(12)]
    locs=[]
    for j in range(12):
        ss=tooth[j]
        a,b=ts[j],ts[(j+1)%12]+(360 if j==11 else 0)
        locs.append([yr,j+1,ss+1,SIGNS[ss],a%360,b%360,(a+b)*.5%360,val[j],home[ss]])
    data=[]
    for i,((x,y),k) in enumerate(zip(P1[yr],ORDER)):
        t,r=degrees(x,y,g)
        z=min(locs,key=lambda row:abs(signed(row[6]-t)))
        left=signed(t-z[4]);right=signed(z[5]-t)
        assert min(left,right)>=0
        data.append([yr,k,names[k],x,y,t,r,z[1],z[2],z[3],int(k==z[8]),left,right,min(left,right),abs(signed(t-z[6]))])
    return geom,evidence,locs,data
def main():
    table('prints','year call_number book canvas width height image_sha256 manifest iiif viewer license manifest_sha256',list(records()))
    radii=[];signs=[];planets=[]
    for y in BKS:
        geom,r,z,p=pairs(y)
        radii.extend(r);signs.extend(z);planets.extend(p)
        print(y,np.round(geom[0],2),' '.join('%.2f/%.1f'%(signed(s[4]-(s[1]-1)*30),s[7]) for s in z))
        print(' '.join('%s %.1f %s %.1f'%(a[1],a[5],a[9],a[-2]) for a in p))
    table('print_rings','year initial r x y cos2 sin2 median close',radii)
    table('print_signs','year place id sign start end middle contrast planet',signs)
    table('print_planets','year planet name x y theta r place sign_number sign agrees after before nearest offset',planets)
if __name__=='__main__':main()
