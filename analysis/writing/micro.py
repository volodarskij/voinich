"""Compare the McCrone fields with public Yale scans, without modifying source files.
Use python3 micro.py /path/to/sources /path/to/scratch. Sources may include
<oid>.jpg and must include micro.pdf. Requires
pdfimages (Poppler), numpy and opencv-python-headless.
"""
from pathlib import Path
import csv,sys,subprocess
from collections import defaultdict
from hashlib import sha256
import cv2 as cv
import numpy as np
from extract import ROOT, readtab, write
cv.setNumThreads(2)
MAP={1:'1',2:'2',3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'10',11:'11,12',
     12:'13',13:'14',14:'15',15:'17,18',16:'19',17:'20'}
CROP=(.032,.032,.968,.883)
def image_path(base,oid):
    path=base/(oid+'.jpg')
    if not path.is_file():raise FileNotFoundError(oid)
    return path

def mono(img):
    return cv.cvtColor(img,cv.COLOR_BGR2GRAY).astype('float32')
def fine(arr):
    return cv.GaussianBlur(arr,(0,0),.65)-cv.GaussianBlur(arr,(0,0),4.)
def readimage(path):
    return cv.imread(str(path),cv.IMREAD_COLOR)
def resize(image,w):
    return cv.resize(image,(int(w),round(image.shape[0]*w/image.shape[1])),interpolation=cv.INTER_AREA)
def crop(img):
    h,w=img.shape[:2]
    l,t,r,b=CROP
    return img[round(h*t):round(h*b),round(w*l):round(w*r)]
def topn(score,n,d):
    for _ in range(n):
        _,m,_,(x,y)=cv.minMaxLoc(score)
        yield x,y,m
        score[max(0,y-d):y+d+1, max(0,x-d):x+d+1]=-10
def coarse(img,small,micro,oid):
    # Scan all possible translations, then retain non-overlapping maxima across scales.
    factor=3
    a,af=small
    acc=[]
    for tw in (102,114,126,138,150,162):
        p=resize(micro,tw//factor)
        t=mono(p)
        f=t-cv.GaussianBlur(t,(0,0),1.8)
        s1=cv.matchTemplate(a,crop(t),cv.TM_CCOEFF_NORMED)
        s2=cv.matchTemplate(af,crop(f),cv.TM_CCOEFF_NORMED)
        for mode,score in enumerate([.5*(s1+s2),s1,s2]):
            for x,y,m in topn(score,5,28):
                acc.append((m,oid,round(factor*(x-CROP[0]*p.shape[1])),round(factor*(y-CROP[1]*p.shape[0])),tw,mode))
    best=[]
    for q in sorted(acc,reverse=True):
        if all((q[2]-p[2])**2+(q[3]-p[3])**2>50**2 for p in best):
            best.append(q)
        if len(best)==14: break
    return best
def refine(img,micro,points):
    # Search small changes of scale / orientation near each broad match.
    results=[]
    patterns={}
    for _,oid,x0,y0,tw,mode in points:
        x1=max(0,x0-37); y1=max(0,y0-37)
        patch=mono(img[y1:y0+165,x1:x0+202])
        hp=fine(patch)
        best=(-10,)
        for w in range(tw-18,tw+20,3):
            for r in (-6,-3,0,3,6):
                if (w,r) not in patterns:
                    t=mono(resize(micro,w));h=t.shape[0]
                    if r:
                        t=cv.warpAffine(t,cv.getRotationMatrix2D((w/2,h/2),r,1),(w,h),borderMode=cv.BORDER_REFLECT)
                    patterns[w,r]=crop(t),crop(fine(t)),h
                t,fh,h=patterns[w,r]
                if t.shape[0]>patch.shape[0] or t.shape[1]>patch.shape[1]: continue
                s1=cv.matchTemplate(patch,t,cv.TM_CCOEFF_NORMED)
                s2=cv.matchTemplate(hp,fh,cv.TM_CCOEFF_NORMED)
                _,m,_,(x,y)=cv.minMaxLoc((s1+s2)/2)
                if m>best[0]:
                    best=(m,oid,x+x1-round(CROP[0]*w),y+y1-round(CROP[1]*h),w,h,r,s1[y,x],s2[y,x])
        if best[0]>-10:results.append(best)
    return results
def run(base,tmp):
    tmp.mkdir(exist_ok=True,parents=True)
    subprocess.run(['pdfimages','-j',str(base/'micro.pdf'),str(tmp/'mac')],check=True)
    captures=defaultdict(set)
    scans={s['oid']:s for s in readtab('scans.tsv')}
    for p in readtab('panels.tsv'):
        for sm in p['mc_samples_on_side'].split(','):
            if sm:captures[sm].update(p['oids'].split(','))
    meta=[]
    data=defaultdict(list)
    for oid in sorted(set.union(*captures.values())):
        pages=[pg for pg,sm in MAP.items() if oid in captures[sm.split(',')[0]]]
        original=image_path(base,oid)
        meta.append(dict(oid=oid,jpg=scans[oid]['jpg'],sha256=sha256(original.read_bytes()).hexdigest()))
        if not pages:continue
        img=readimage(original)
        H,W=img.shape[:2]
        assert (W,H)==(int(scans[oid]['width']),int(scans[oid]['height'])),(oid,W,H)
        a=mono(cv.resize(img,(round(W/3),round(H/3)),interpolation=cv.INTER_AREA))
        small=a,a-cv.GaussianBlur(a,(0,0),1.8)
        for pg in pages:
            micro=readimage(tmp/f'mac-{2*pg-1:03}.jpg')
            points=coarse(img,small,micro,oid)
            rr=refine(img,micro,points)
            data[pg]+=rr
            print(pg,oid,' | '.join(f'{x},{y} w{w} r{r}: {u:.2f}/{v:.2f}' for m,_,x,y,w,h,r,u,v in sorted(rr,reverse=True)[:2]),flush=True)
    rows=[]
    for pg in sorted(data):
        emitted=[]
        for m,oid,x,y,w,h,r,u,v in sorted(data[pg],reverse=True):
            if any(oid==k and (x-i)**2+(y-j)**2<55**2 for k,i,j in emitted):continue
            emitted.append((oid,x,y))
            rows.append(dict(pdf_page=pg,samples=MAP[pg],rank=len(emitted),oid=oid,x=x,y=y,width=w,height=h,
               rotation_deg=r,mean=f'{m:.4f}',NCC=f'{u:.4f}',band_NCC=f'{v:.4f}',
               yale_roi=f'https://collections.library.yale.edu/iiif/2/{oid}/{max(x,0)},{max(y,0)},{w},{h}/full/0/default.jpg',
               micro='https://www.ic.unicamp.br/~stolfi/voynich/docs/McCroneReport/McCronemicrographs-003.pdf#page='+str(pg)))
            if len(emitted)==5:break
    write('micro_matches.tsv',rows)
    write('micro_scans.tsv',meta)
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
