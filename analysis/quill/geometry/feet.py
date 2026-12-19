"""Estimate starts of crescents from the cross-sections *under* the bar.
No height or width from the letter box enters the estimate. Crops may contain
a small piece of the transverse stroke when line baseline is off.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lib import *
from PIL import Image

def edgeprof(band,h,theta=.19):
    l,dk=np.percentile(band,[90,3])
    if l-dk<24:return
    g=np.clip((((l-band)/(l-dk))-theta)/.62,0.,1.)
    # Integrated ink profile, then short horizontal smooth.
    profile=g.sum(0)/h
    radius=max(1,int(round(h*.075)))
    pr=np.convolve(profile,np.ones(2*radius+1)/(2*radius+1),mode='same')
    scale=np.percentile(pr,91)
    if scale<.115:return
    r=max(3,round(.205*h));c=np.r_[0,np.cumsum(pr)]
    # For each cut, average on the right, minus average on the left.
    grad=np.zeros(len(pr))
    grad[r:len(pr)-r+1]=(c[2*r:]-2*c[r:-r]+c[:-2*r])/(r*scale)
    return g,pr/scale,grad,scale
def findfeet(band,x,h,theta=.19):
    res=edgeprof(band,h,theta)
    if not res:return
    g,prof,grad,scale=res
    peaks=np.flatnonzero((grad>np.roll(grad,1))&(grad>=np.roll(grad,-1))&(grad>.162))
    starts=[]
    u=x/h
    def choose(pos,lo,hi,sig,threshold=.2):
        allpts=peaks[(u[peaks]>=lo)&(u[peaks]<=hi)]
        if not len(allpts):return
        score=grad[allpts]*np.exp(-.5*((u[allpts]-pos)/sig)**2)
        if max(score)<threshold:return
        return allpts[np.argmax(score)]
    a=choose(.06,-.53,.61,.38)
    if a is None:return
    b=choose(u[a]+1.53,u[a]+.77,u[a]+2.50,.54)
    if b is None:return
    c=choose(u[b]+1.22,u[b]+.66,u[b]+2.15,.42)
    if grad[a]+grad[b]<.68:return
    # More accurate boundaries between adjacent components at projection minima
    def split(a,b):
        off=round(.18*h)
        r=a+off
        return int(r+np.argmin(prof[r:b]))
    def span(a,end):
        s=max(0,a-round(.2*h))
        piece=g[:,s:end]
        mass=piece.sum()
        ys=piece.sum(1)
        if mass<.01:return [0,0,0,0]
        cs=np.cumsum(ys)/mass
        q=int(np.argmax(cs>=.945))
        xm=(piece.sum(0)@x[s:end])/mass
        ym=(ys@np.arange(len(ys)))/mass
        return [q,round(xm,3),round(ym,3),round(mass/(h*h),4)]
    end1=split(a,b);end2=split(b,c) if c is not None else min(len(x),b+round(h))
    start1,end1_x,end1_y,m1=span(a,end1)
    start2,end2_x,end2_y,m2=span(b,end2)
    space=int(x[b]-x[a])
    return dict(first=int(x[a]),second=int(x[b]),third=int(x[c]) if c is not None else '',
                foot=space,centres=round(end2_x-end1_x,3),skew=start2-start1,midtilt=round(end2_y-end1_y,3),
                after=int(x[c]-x[b]) if c is not None else '',margin=int(x[c]-x[a])if c is not None else '',
                strength1=round(grad[a],4),strength2=round(grad[b],4),strength3=round(grad[c],4)if c is not None else '',
                bottom1=start1,bottom2=start2,depth=round(scale,4),area1=m1,area2=m2,
                shift1=round(end1_x-x[a],3),shift2=round(end2_x-x[b],3),gap=round(min(prof[a:b]),3))

def grab(img,line,origin,h,lo=.60,hi=.45,theta=.19):
    x=np.arange(int(-1.32*h),int(5.45*h)+1,dtype=float)
    xx=np.rint(origin+x).astype(int);yy=np.arange(-int(np.floor(lo*h)),int(np.ceil(hi*h))+1)
    iy=np.rint(base(line,xx)).astype(int)[None,:]+yy[:,None]
    if np.min(iy)<0 or np.max(iy)>=img.shape[0] or np.min(xx)<0 or np.max(xx)>=img.shape[1]:return
    band=img[iy,xx]
    m=findfeet(band,x,h,theta)
    if m is None:return
    m['origin']=origin;m['lo']=int(yy[0]);m['hi']=int(yy[-1])
    for key in ['bottom1','bottom2']:m[key]+=m['lo']
    return m

def covariates(d,k,wrow,wg):
    G=d['glyphs'];W=d['words'];g=G[k]; wi=g[0];w=W[wi];i=w[1];line=d['lines'][i];idg=wg[wi]
    assert k==idg[0]
    x=g[2][0];H=line[4][4];j=wrow[i].index(wi)
    px=0;rax=None
    if j>0 and W[wrow[i][j-1]][2]:px=W[wrow[i][j-1]][2][2]
    if j+1<len(wrow[i]) and W[wrow[i][j+1]][2]:rax=W[wrow[i][j+1]][2][0]
    ng=[G[m] for m in idg[1:]]
    nx=ng[0][2][0] if ng[0][2] else None
    nw=ng[0][2][2]-nx if nx else None
    th=ng[1][2][0] if len(ng)>1 and ng[1][2] else None
    end=max(r[2][2]for r in [g]+ng if r[2])
    return dict(p=d['folio'],q=d['quire'],sheet=d['bifolio'],hand=d['hand'],line=line[0],id=w[0],word=w[3],
               key=w[3][2:],bit=int(g[1]=='sh'),h=H,idx=k,x=x,y=round(base(line,x),2),
               width=g[2][2]-x,order=j+1,n=len(wrow[i]),nxt=ng[0][1],nxtT=ng[0][3],
               offset_next=nx-x if nx else '',nxtwidth=nw or '',off3=th-nx if nx and th else '',
               prev=W[wrow[i][j-1]][3]if j else '',next=W[wrow[i][j+1]][3] if j+1<len(wrow[i])else '',
               gapPrev=x-px if px else '',gapAfter=rax-end if rax is not None else '',
               leftOver=end-nx if nx else '',wordwidth=end-x,
               restT=int(all(t[2] and t[3]=='T1' for t in ng)),frac=round(x/d['width'],6),sect=d['section'],lang=d['language'])
def collect(p,rows):
    d=data(p);wrow,wg,_=index(d)
    with Image.open(photo(p)) as im:
        assert im.size==(d['width'],d['height'])
        img=np.asarray(im.getchannel('G'))
    items=[]
    for row in rows:
        k=int(row['idx']);g=d['glyphs'][k]; wi=g[0];w=d['words'][wi];i=w[1];line=d['lines'][i]
        if len(wg[wi])<2 or not checkb(line):continue
        a=covariates(d,k,wrow,wg)
        h=a['h'];x=a['x']
        variants=[('main',x,.60,.45,.19),('low',x,.40,.45,.19),('thick',x,.60,.45,.42),
                  ('left',x-round(h*.25),.60,.45,.19),('right',x+round(h*.25),.60,.45,.19)]
        if a['offset_next']!='':variants.append(('behind',x+a['offset_next']-round(2.56*h),.60,.45,.19))
        if a['gapPrev']!='' and 0<a['gapPrev']<3.6*h:
            variants.append(('ahead',x-a['gapPrev']+round(1.33*h),.60,.45,.19))
        for mode,origin,lo,hi,theta in variants:
            m=grab(img,line,origin,h,lo,hi,theta)
            if m:
                absA=m['first']+origin
                m.update(a0=absA,b0=m['second']+origin,c0=m['third']+origin if m['third']!='' else '',
                         xerror=absA-x,tosecond=x+a['offset_next']-absA if a['offset_next']!='' else '')
                items.append(dict(**a,mode=mode,**m))
    return items

def candidates(tag):
    rows=read('geometry/windows.tsv')
    todo=defaultdict(list)
    for r in rows:
        if mixdev(r['q'])!=tag or not r['H'] or r['matched']!='1' or r['initial']!='1' or not r['word'][2:] or r['picture']!='1':continue
        todo[r['page']].append(r)
    return todo
def run(tag='pilot'):
    todo=candidates(tag)
    print(tag,sum(map(len,todo.values())),flush=True)
    results=[z for p,rr in todo.items() for z in collect(p,rr)]
    tsv('geometry/feet_'+tag+'.tsv',results)
    for mode,c in Counter(row['mode']for row in results).items():print(mode,c)
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'pilot')
