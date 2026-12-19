"""Secondary search CF MICRO_PLAN. Search all orientations in steps of 10 degrees.
All coordinates are in the unrotated, full-size Yale image. The angle is the
rotation applied to the micrograph to make its axes match the Yale image,
positive anticlockwise. A high peak on a plain edge can be spurious.
"""
from pathlib import Path
import sys,math
from collections import defaultdict
from micro import MAP,readtab,write,readimage,mono,image_path,fine,crop,resize,cv,np,topn,CROP
cv.setNumThreads(1)
def transform(center,angle,offset):
    A=cv.getRotationMatrix2D(tuple(float(x) for x in center),angle,1)
    A[:,2]+=np.asarray(offset)-center
    return A
def project(matrix,x,y):
    return (matrix @ np.array([x,y,1])).tolist()
def highpass(gray):
    return gray-cv.GaussianBlur(gray,(0,0),1.65)
def sweep(img,micro,oid):
    factor=4
    H,W=img.shape[:2]
    page=mono(cv.resize(img,(round(W/factor),round(H/factor)),interpolation=cv.INTER_AREA))
    h,w=page.shape
    models=[]
    for tw in [112,132,152]:
        t=mono(resize(micro,tw//factor))
        u,v=t.shape
        models.append((tw,crop(t),crop(highpass(t)),v/2-round(v*CROP[0]),u/2-round(u*CROP[1])))
    maxima=[]
    for angle in range(-180,180,10):
        rad=math.radians(angle)
        c,s=abs(math.cos(rad)),abs(math.sin(rad))
        w1=math.ceil(w*c+h*s);h1=math.ceil(h*c+w*s)
        A=transform((w/2,h/2),-angle,(w1/2,h1/2))
        B=cv.invertAffineTransform(A)
        layer=cv.warpAffine(page,A,(w1,h1),borderValue=200)
        f=highpass(layer)
        for tw,t,g,dx,dy in models:
            s1=cv.matchTemplate(layer,t,cv.TM_CCOEFF_NORMED)
            s2=cv.matchTemplate(f,g,cv.TM_CCOEFF_NORMED)
            score=(s1+s2)/2
            for x,y,m in topn(score,5,17):
                a,b=project(B,x+dx,y+dy)
                if not(7<a<w-7 and 7<b<h-7):continue
                maxima.append((m,oid,a*W/w,b*H/h,tw,angle))
    return maxima
def unique(points,dist=57,n=20):
    best=[]
    for p in sorted(points,reverse=True):
        if all(p[1]!=q[1] or (p[2]-q[2])**2+(p[3]-q[3])**2>dist*dist for q in best):
            best.append(p)
            if len(best)==n:break
    return best
def detailed(img,micro,points):
    cache={}
    def scaled(w):
        if w not in cache:
            t=mono(resize(micro,w))
            cache[w]=(crop(t),crop(fine(t)),w/2-round(CROP[0]*w),t.shape[0]/2-round(CROP[1]*t.shape[0]),t.shape[0])
        return cache[w]
    for p in points:
        _,oid,x0,y0,tw,angle=p
        x0=round(x0);y0=round(y0)
        a=max(0,x0-180);b=max(0,y0-180)
        part=mono(img[b:y0+180,a:x0+180])
        best=(-10,)
        for halfangle,step,halfwidth,dw,dist in [(10,5,18,3,27),(3,1,3,1,11)]:
            for phi in range(angle-halfangle,angle+halfangle+1,step):
                radius=int((tw+halfwidth)/2+dist+4)
                A=transform((x0-a,y0-b),-phi,(radius,radius))
                B=cv.invertAffineTransform(A)
                cut=cv.warpAffine(part,A,(2*radius,2*radius),borderValue=195)
                high=fine(cut)
                for ww in range(tw-halfwidth,tw+halfwidth+1,dw):
                    t,g,dx,dy,hh=scaled(ww)
                    lx=round(radius-dx)-dist;ly=round(radius-dy)-dist
                    window=np.s_[ly:ly+t.shape[0]+2*dist,lx:lx+t.shape[1]+2*dist]
                    s1=cv.matchTemplate(cut[window],t,cv.TM_CCOEFF_NORMED)
                    s2=cv.matchTemplate(high[window],g,cv.TM_CCOEFF_NORMED)
                    _,m,_,(x,y)=cv.minMaxLoc((s1+s2)/2)
                    if m>best[0]:
                        xx,yy=project(B,x+lx+dx,y+ly+dy)
                        best=(m,oid,xx+a,yy+b,ww,phi,hh,s1[y,x],s2[y,x])
            _,_,x0,y0,tw,angle=best[:6]
        yield best
def run(base,tmp,pgs):
    scans=defaultdict(set)
    for row in readtab('micro_matches.tsv'):
        if row['rank']=='1':
            pg=int(row['pdf_page'])
            if pgs and pg not in pgs:continue
            choices={12:['1006229','1006230'],13:['1006229','1006230'],15:['1006200','1006201']}.get(pg,[row['oid']])
            for oid in choices:scans[oid].add(pg)
    data=defaultdict(list)
    for oid,imgs in sorted(scans.items(),key=lambda p:(15 not in p[1],p[0])):
        img=readimage(image_path(base,oid))
        for pg in sorted(imgs):
            mic=readimage(tmp/f'mac-{2*pg-1:03}.jpg')
            peaks=sweep(img,mic,oid)
            res=list(detailed(img,mic,unique(peaks,n=16)))
            data[pg]+=res
            print('pg',pg,oid,' '.join(f'({x:.0f},{y:.0f}) w{w} r{p} {m:.3f}' for m,k,x,y,w,p,*_ in unique(res,n=2)),flush=True)
    rows=[]
    for pg,values in sorted(data.items()):
        for rank,(m,oid,x,y,w,r,h,u,v) in enumerate(unique(values,n=5),start=1):
            a,b=round(x),round(y)
            rows.append(dict(pdf_page=pg,samples=MAP[pg],rank=rank,oid=oid,cx=a,cy=b,width=w,height=h,
              rotation_deg=(r+180)%360-180,mean=f'{m:.4f}',NCC=f'{u:.4f}',band_NCC=f'{v:.4f}',
              yale_roi=f'https://collections.library.yale.edu/iiif/2/{oid}/{max(0,a-110)},{max(0,b-110)},220,220/full/0/default.jpg',
              micro='https://www.ic.unicamp.br/~stolfi/voynich/docs/McCroneReport/McCronemicrographs-003.pdf#page='+str(pg)))
    write('angles.tsv' if not pgs else 'subset.tsv',rows)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),set(map(int,sys.argv[3:])))
