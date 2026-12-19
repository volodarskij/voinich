"""Locate Zandbergen's examples in Beinecke MS 408. Only writes measurements."""
from sources import *
import numpy as np
import cv2 as cv
from multiprocessing import Pool
cv.setNumThreads(1)
NAMES='f16r f20v f24v f39r f39r_2 f42r f50v f79r f80r f83r f102v2 f112r'.split()
def example(name):
    p=name.split('_')[0]
    fname=p+'_corr'+('2' if '_' in name else '')+'.jpg'
    src='https://www.voynich.nu/img/clips/'+fname
    a=cv.imread(str(scan(p)),0)
    b=cv.imread(str(IN/fname),0)
    assert b.shape==(96,216)
    small=cv.resize(a,None,fx=.3333333,fy=.3333333,interpolation=cv.INTER_AREA)
    def score(image,scale,k):
        t=cv.resize(b,(round(216*k*scale),round(96*k*scale)),interpolation=cv.INTER_LINEAR)
        m=cv.matchTemplate(image,t,cv.TM_CCOEFF_NORMED)
        _,v,_,(x,y)=cv.minMaxLoc(m)
        return v,k,x,y,t.shape
    v,s,x,y,_=max(score(small,1/3,k/20) for k in range(16,35))
    xx,yy=max(0,x*3-64),max(0,y*3-64)
    sub=a[yy:y*3+round(96*s)+64,xx:x*3+round(216*s)+64]
    v,s,x,y,(h,w)=max(score(sub,1,(round(s*100)+k)/100) for k in range(-5,6))
    x+=xx;y+=yy
    ws=nearest(p,x+w/2,y+h/2,2)
    return dict(name=name,page=p,region=boxstr([x,y,x+w,y+h]),r=round(v,5),scale=s,nearest=ws[0][0],eva=ws[0][3],second=ws[1][0],evasecond=ws[1][3],clip=src,source=url(p,[x,y,x+w,y+h]),sha=sha(IN/fname))
if __name__=='__main__':
    with Pool(3) as pool:
        write(OUT/'located.tsv',pool.map(example,NAMES))
