"""Locate the public examples of corrections and page layout against Yale originals."""
from register import image_path
from extract import readtab,write
from hashlib import sha256
from pathlib import Path
import sys
import cv2 as cv
cv.setNumThreads(1)
def match(page,clip):
    h,w=clip.shape;H,W=page.shape
    fac=4
    arr=cv.resize(page,(round(W/fac),round(H/fac)),interpolation=cv.INTER_AREA)
    best=(-1,0,0,1)
    scales=[1,.96,1.04,.9,1.1,.8,1.2,1.4,.65,1.5,2,2.5,3,3.5,4,4.5,5]
    if w==500:scales=[v/50 for v in range(115,206)]
    for scale in scales:
        ww=round(w*scale/fac);hh=round(h*scale/fac)
        if ww>=W/fac or hh>=H/fac:continue
        m=cv.resize(clip,(ww,hh),interpolation=cv.INTER_AREA)
        _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(arr,m,cv.TM_CCOEFF_NORMED))
        if s>best[0]:best=s,x*W/arr.shape[1],y*H/arr.shape[0],scale
        if s>.90: break
    s,x,y,scale=best
    ix=max(0,int(x)-48);iy=max(0,int(y)-36)
    crop=page[iy:round(y+h*scale)+65,ix:round(x+w*scale)+100]
    winner=(-1,)
    for j in [0,-1,1,-2,2,-4,4,-6,6,-8,8]:
        s=scale*(1+j/100)
        ww=round(w*s); hh=round(h*s)
        if ww>crop.shape[1] or hh>crop.shape[0]:continue
        m=cv.resize(clip,(ww,hh),interpolation=cv.INTER_CUBIC if s>1 else cv.INTER_AREA)
        _,score,_,(xx,yy)=cv.minMaxLoc(cv.matchTemplate(crop,m,cv.TM_CCOEFF_NORMED))
        if score>winner[0]:winner=score,ix+xx,iy+yy,ww,hh
        if score>.991:break
    return winner
def run(base):
    scans={r['oid']:r for r in readtab('scans.tsv')}
    panels={p['panel']:p for p in readtab('panels.tsv')}
    meta=[]; spots=[]
    for code in '16r_corr 20v_corr 24v_corr 39r_corr 39r_corr2 42r_corr 50v_corr 79r_corr 80r_corr 83r_corr 102v2_corr 112r_corr 1r_title 42r_centred 42r_rightj 88v 105r'.split():
        name='f'+code
        panel=name.split('_')[0]
        fname=name+('' if 'corr' in code else '_clip')+'.jpg'
        url='https://www.voynich.nu/img/clips/'+name+'.jpg'
        oid=panels[panel]['oids']
        page=cv.imread(str(image_path(base,scans[oid])),0)
        clip=cv.imread(str(base/fname),0)
        meta.append(dict(filename=fname,url=url,sha256=sha256((base/fname).read_bytes()).hexdigest()))
        m,x,y,w,h=match(page,clip)
        print(name,round(m,3),x,y,w,h,flush=True)
        spots.append(dict(name=name,panel=panel,oid=oid,x=x,y=y,width=w,height=h,ncc=f'{m:.5f}',source=url,
                    roi=f'https://collections.library.yale.edu/iiif/2/{oid}/{x},{y},{w},{h}/full/0/default.jpg'))
    write('clips.tsv',spots)
    write('clips_inputs.tsv',meta)
if __name__=='__main__':run(Path(sys.argv[1]))
