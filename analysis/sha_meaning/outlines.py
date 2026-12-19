"""Count peaks of traced strokes with OpenCV, preserving raw source images.
The visible outline of a star may be inside a thin pen stroke or enclose filled
paint. Vote across plausible brightness cutoffs and reject indefinite shapes.
"""
from collections import defaultdict, Counter
import os,math
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import cv2,numpy as np
from stars import RDIR, BASE, marks, table
from rays import banned, K

SIZE=110
MORPH=[cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r)) for r in (3,5,7)]
GOALS=(.04,.07,.10,.135)


def candidate(contour):
    if len(contour)<55:return
    area=cv2.contourArea(contour)
    if not 480<area<16200:return
    if cv2.pointPolygonTest(contour,(float(SIZE),float(SIZE)),True)<2:return
    length=cv2.arcLength(contour,True)
    if not 150<length<1650:return
    mu=cv2.moments(contour)
    cx=mu['m10']/area;cy=mu['m01']/area
    pts=contour[:,0,:]
    if np.min(pts)<2 or np.max(pts)>=SIZE*2-2:return
    shift=math.hypot(cx-SIZE,cy-SIZE)
    scale=math.sqrt(area/np.pi)
    if shift>scale*.72:return
    # General validity of a non-circular, roughly isotropic radiate shape.
    v=pts[:,0]-cx+1j*(pts[:,1]-cy)
    q10,q60,q91,q98=np.percentile(abs(v),(10,60,91,98))
    if q91<q10*1.35 or q98>q91*1.65 or q91>q10*5.7:return
    quality=math.exp(-.5*((shift/(.35*scale))**2+((q91/scale-1.6)/.49)**2+((length/scale-15)/9)**2))
    if quality<.025:return
    # For each direction use the farthest point on the stroke, then smooth
    # its polar envelope and count peaks that rise on both sides.
    angles=((np.angle(v)*180/np.pi+360).round().astype(int)%360)
    data=np.zeros(360)
    np.maximum.at(data,angles,abs(v))
    good=np.flatnonzero(data)
    if len(good)<68:return
    radius=np.interp(np.arange(360),good,data[good],period=360)
    radius=np.convolve(np.r_[radius[-3:],radius,radius[:3]],np.array([1.,2.,3.,5.,3.,2.,1.])/17,mode='valid')
    peaks=(radius>np.roll(radius,1))&(radius>=np.roll(radius,-1))&(radius>scale*.80)
    indexes=np.flatnonzero(peaks)
    if len(indexes)<4:return
    prominence=[]
    for j in indexes:
        left=radius[(j-np.arange(1,31))%360]
        right=radius[(j+np.arange(1,31))%360]
        if left[:11].max()>radius[j] or right[:11].max()>radius[j]:continue
        rel=(radius[j]-max(left.min(),right.min()))/q91
        prominence.append((j,rel,radius[j]/q91))
    if len(prominence)<4:return
    return quality,prominence


def count(image,x,y):
    # Transient binary arrays are used only to trace connected ink components.
    patch=image[y-SIZE:y+SIZE,x-SIZE:x+SIZE]
    baseline=cv2.GaussianBlur(patch,(3,3),.95)
    cutoffs=np.unique(np.quantile(baseline[36:-36,36:-36],(.02,.04,.06,.085,.11,.145,.18,.22,.28,.34)).round())
    totals=np.zeros((len(GOALS),len(K)))
    best=0; record=None
    n=0
    for level in cutoffs:
        mask=cv2.compare(baseline,float(level),cv2.CMP_LT)
        for bg in [mask]+[cv2.morphologyEx(mask,cv2.MORPH_CLOSE,m) for m in MORPH]:
            contours,_=cv2.findContours(bg,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
            for contour in contours:
                ans=candidate(contour)
                if ans is None:continue
                q,pts=ans
                n+=1
                for j,limit in enumerate(GOALS):
                    v=np.array([(a,p,h) for a,p,h in pts if p>=2*limit and h>=.62])
                    if not 5<=len(v)<=10:continue
                    a=np.sort(v[:,0]);steps=np.diff(np.r_[a,a[0]+360])
                    weight=q*math.exp(-.5*((steps.std()/steps.mean()/.36)**2+(v[:,2].std()/.22)**2))
                    weight*=min(v[:,1].mean(),.55)
                    totals[j,len(v)-5]+=weight
                    if j==2 and weight>best:
                        best=weight
                        record=','.join(str(int(t)) for t in a)
    return n,record or '',totals


def measure():
    cv2.setNumThreads(1)
    records=marks();rows=[]
    for oid in sorted(set(r[4] for r in records)):
        image=cv2.imread(str(RDIR/'scans'/(oid+'.jpg')),cv2.IMREAD_GRAYSCALE)
        for r in records:
            name,ring,pos,card,resource,x,y,ok=r[:8]
            if not x or oid!=resource:continue
            n,p,sc=count(image,x,y)
            rows.append([name,card,n,p,*[round(float(z),6) for z in sc.ravel()]])
        del image
    table('outline_power.tsv','address card n sample_angles '+' '.join(str(i)+'_'+str(k) for i in range(len(GOALS)) for k in K),rows)


def values():
    import csv
    out={}
    for r in csv.DictReader((BASE/'outline_power.tsv').open(),delimiter='\t'):
        out[r['address']]=np.array([[float(r[str(j)+'_'+str(k)]) for k in K] for j in range(len(GOALS))])
    return out


def develop():
    source=values();hold=banned()
    x=[r for r in marks() if r[9] and r[0] not in hold]
    data=[]
    for j in [0,1,2,3,'total']:
        arr=np.array([source[r[0]][j] if j!='total' else source[r[0]].sum(axis=0) for r in x])
        true=np.array([r[9] for r in x])
        pred=np.where(arr.sum(axis=1)>0,K[np.argmax(arr,axis=1)],0)
        hits=pred==true
        counts=Counter(pred)
        data.append([j,len(x),sum(hits),sum(pred==0),*[int(hits[true==k].sum()) for k in K],*[counts[k] for k in K]])
    table('outline_calibration.tsv','method n hits missing h5 h6 h7 h8 h9 h10 p5 p6 p7 p8 p9 p10',data)
    for r in data:print(*r)


if __name__=='__main__':
    measure()
    develop()
