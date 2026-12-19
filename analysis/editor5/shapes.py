"""Independent of any scores. Extract descriptors of strokes from unedited Yale files."""
from sources import *
from multiprocessing import Pool
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
GLYPHS=('n','k','f','s','sh','t')
REVIEW=read(IN/'review.tsv')
SKIP={r['word'].rsplit('.',1)[0] for r in REVIEW}|{'f66r.82','f17r.13','f116v.1'}
OVERRIDES={('f24v.6.w3','s'):[1163,956,1201,1011],('f81v.13.w2','s'):[1246,1206,1291,1240],('f66r.82.w2','n'):[463,3177,492,3216]}
MARK={(r['word'],r['test']):r['id'] for r in REVIEW if r['test']!='.' and '?' not in r['test']}
MODES=('base','faint','deep','wide')
NDIM=8+25+12*6
def percentile(a,q):
    b=np.bincount(a.ravel(),minlength=256)
    return np.searchsorted(np.cumsum(b),np.maximum(1,np.ceil(np.array(q)*a.size)))
def contrast(z):
    if z.size<30:return None
    low,mid,high=percentile(z,[.035,.13,.80])
    if high-low<20:return None
    return (float(high-mid),float(high-low),float(high))
def shape(a,threshold,margin,cap=False):
    """Fixed descriptor. Local contrast only defines the contour, not a feature."""
    h,w=a.shape
    if min(h,w)<6:return None
    m=(a<threshold).astype(np.uint8)
    if cap:
        m=m[:max(6,round(.42*h))].copy()
        h=len(m)
    y,x=m.nonzero()
    if len(y)<24 or len(y)>h*w*.72:return None
    sorted_x=np.sort(x)
    sorted_y=np.sort(y)
    q=int(len(x)*.02)
    x0,x1=sorted_x[q],sorted_x[-1-q]
    y0,y1=sorted_y[q],sorted_y[-1-q]
    H=float(y1-y0+1);W=float(x1-x0+1)
    if min(H,W)<5:return None
    # Positions, finial reach and direction. Normalized by the inked box, not by physical size.
    gx=np.clip((x-x0)/W,0,.99999)
    gy=np.clip((y-y0)/H,0,.99999)
    up=gx[gy<.40];down=gx[gy>.58];mid=gx[(gy>=.4)&(gy<=.58)]
    if min(len(up),len(down))<3:return None
    reach=(np.median(down)-np.partition(up,len(up)//10)[len(up)//10])*W/H
    props=np.array([np.clip(np.log(H/W),-1.6,1.6)/1.6,np.clip(reach,-1,1.5),
        up.mean()-.5,down.mean()-.5,np.std(up),np.std(down),
        (mid.mean()-.5 if len(mid) else 0.),len(up)/len(gx)-len(down)/len(gx)])
    cells=np.bincount((gy*5).astype(int)*5+(gx*5).astype(int),minlength=25)
    grid=np.sqrt(cells/cells.sum())
    # Local orientations of boundaries only. Do not count the walls of the crop.
    Y,X=np.nonzero(cv.morphologyEx(m,cv.MORPH_GRADIENT,np.ones((3,3),np.uint8)))
    valid=(Y>0)&(X>0)&(Y<h-1)&(X<w-1)
    Y,X=Y[valid],X[valid]
    if len(Y)<12:return None
    dx=cv.Sobel(m,cv.CV_32F,1,0,ksize=5)[Y,X]
    dy=cv.Sobel(m,cv.CV_32F,0,1,ksize=5)[Y,X]
    degree=np.mod((np.arctan2(dy,dx)*(6/np.pi)),6)
    b=np.floor(degree).astype(int);v=degree-b
    loc=(np.clip((Y-y0)*4//int(H),0,3)*3+np.clip((X-x0)*3//int(W),0,2))*6
    hist=np.bincount(loc+b%6,weights=1-v,minlength=72)+np.bincount(loc+(b+1)%6,weights=v,minlength=72)
    hog=np.sqrt(hist/hist.sum())
    return np.concatenate([props*.70,grid,hog]).astype(np.float32)
def measure(z,blur,box,g):
    x,y,X,Y=box
    if min(x,y)<2 or Y>z.shape[0]-2 or X>z.shape[1]-2:return None
    a=z[y:Y,x:X];b=blur[y:Y,x:X]
    if min(a.shape)<8 or max(a.shape)>230:return None
    con=contrast(a)
    if not con or con[1]<26:return None
    weight,span,white=con
    threshold=white-.42*span
    binmask=(b<threshold).astype(np.uint8)
    if not .035<binmask.mean()<.73:return None
    perimeter=np.count_nonzero(cv.morphologyEx(binmask,cv.MORPH_GRADIENT,np.ones((3,3),np.uint8)))
    # Density at two inner quantiles, thickness proxy, ground, scale. Controls only.
    ink=np.asarray([span/255,weight/255,2*binmask.sum()/max(1,perimeter),white/255,np.log(a.size),binmask.mean()],np.float32)
    values=np.full((4,NDIM),np.nan,dtype=np.float32)
    for k,th in enumerate((.42,.32,.52,.42)):
        if k==3:
            add=max(3,round(.22*(Y-y))) if g=='n' else 3
            patch=blur[y-2:Y+2,max(0,x-add):X+2]
        else:patch=b
        feat=shape(patch,white-th*span,0,cap=(g=='sh'))
        if feat is not None:values[k]=feat
    if np.isnan(values[0]).any():return None
    return ink,values
def stripinfo(f):
    for j,(wi,g,bb,tier,conf,trust) in enumerate(f['glyphs']):
        w=f['words'][wi];line=f['lines'][w[1]]
        manual=(w[0],g) in OVERRIDES
        if manual:bb=OVERRIDES[(w[0],g)]
        if not bb:continue
        yield j,wi,w,line,g,bb,tier,conf,manual
def extract(page):
    f=fol(page)
    z=cv.imread(str(scan(page)),1)[:,:,1].copy()
    assert z.shape==(f['height'],f['width'])
    blur=cv.GaussianBlur(z,(3,3),.65)
    neighbors=defaultdict(list)
    for j,wi,w,l,g,b,ti,cf,man in stripinfo(f):
        x,y,X,Y=b
        if min(x,y)<0 or g in ('?',) or ti not in ('T1','TA') or man:continue
        con=contrast(z[y:Y,x:X])
        if con is not None:neighbors[l[0]].append((j,con[1]))
    rows=[];F=[];I=[]
    for j,wi,w,l,g,b,ti,cf,man in stripinfo(f):
        if g not in GLYPHS:continue
        case=MARK.get((w[0],g),'')
        if not (ti=='T1' and l[1]=='P') and not case and page not in ['f115r','f116v']:continue
        if case=='30':continue
        if g=='n' and j+1<len(f['glyphs']) and f['glyphs'][j+1][0]==wi:continue
        z1=measure(z,blur,b,g)
        if z1 is None:continue
        ink,shapes=z1
        context=[v for jj,v in neighbors[l[0]] if 0<abs(jj-j)<=5]
        dc=int(round(float(ink[0])*255))-np.median(context) if len(context)>=3 else ''
        def near(d):
            k=j+d
            if k<0 or k>=len(f['glyphs']):return '#'
            z=f['glyphs'][k]
            return z[1] if z[0]==wi else '#'
        fit=int(f['hand'] in ('1','2','3','4','5') and page not in ('f115r','f116v') and ti=='T1' and l[1]=='P' and l[0] not in SKIP and not man and not case)
        rows.append(dict(p=page,sheet=f['bifolio'],hand=f['hand'] or '?',section=f['section'],lang=f['language'],j=j,line=l[0],word=w[0],eva=w[3],g=g,box=boxstr(b),tier='manual' if man else ti,pre=near(-1),post=near(1),eligible=fit,case=case,contrast=int(round(float(ink[0])*255)),delta=dc,nlocal=len(context),v_all=int(np.isfinite(shapes).all()),confidence=cf))
        I.append(ink);F.append(shapes)
    return rows,I,F
def build(pages_to_use=None):
    rows=[];ink=[];shapes=[]
    use=pages_to_use or pages()
    with Pool(4) as pool:
        for i,(r,a,b) in enumerate(pool.imap(extract,use)):
            rows+=r;ink+=a;shapes+=b
            if i%50==0:print(i,len(rows),flush=True)
    print('retained',len(rows),Counter((r['g'],r['hand']) for r in rows if r['eligible'] and r['hand']=='5'))
    print('cases',[(r['case'],r['word'],r['g']) for r in rows if r['case']])
    if pages_to_use is not None:return
    write(OUT/'glyphs.tsv',rows)
    np.savez_compressed(IN/'measures.npz',f=np.asarray(shapes),ink=np.asarray(ink))
if __name__=='__main__':build()
