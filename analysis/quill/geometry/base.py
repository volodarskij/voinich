"""Recover lateral spacing without reading the tops, in a low strip of ink."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lib import *
from PIL import Image
def steps(v):
    edge=np.diff(np.r_[False,v,False].astype(np.int8))
    return list(zip(np.flatnonzero(edge>0),np.flatnonzero(edge<0)))
def findpair(x,v,h):
    intervals=steps(v)
    cand=[]
    for i,((a,b),(c,d)) in enumerate(zip(intervals,intervals[1:])):
        if not (.065*h<=b-a<=.99*h and .065*h<=d-c<=.99*h):continue
        xa=x[a];xb=x[b-1]+1;xc=x[c];xd=x[d-1]+1
        dx1=(xa+xb)/2/h;dx2=(xc+xd)/2/h
        if not (-.48<=dx1<=1.09 and .80<=dx2<=2.90 and .72<=dx2-dx1<=2.80):continue
        penalty=(dx1-.22)**2+(.6*(dx2-1.87))**2
        if i and intervals[i-1][1]>a-.12*h:penalty+=.4
        nxt=None
        if i+2<len(intervals):
            e,f=intervals[i+2]
            if .055*h<=f-e<=1.25*h:nxt=x[e]
        cand.append((penalty,[xa,xb,xc,xd,nxt]))
    return min(cand,key=lambda r:r[0])[1] if cand else None

def measure(band,x,h,quant=.43):
    light=np.percentile(band,90);dark=np.percentile(band,4)
    if light-dark<26:return None
    vv=band<light-quant*(light-dark)
    hits=[findpair(x,row,h) for row in vv]
    inds=[i for i,t in enumerate(hits) if t]
    if len(inds)<max(3,len(band)*.33):return None
    xs=np.array([hits[i][:4] for i in inds],float)
    median=np.median(xs,axis=0)
    near=np.max(abs(xs-median),axis=1)<.32*h
    if sum(near)<max(3,len(band)*.25):return None
    aa,bb,cc,dd=map(float,np.median(xs[near],axis=0))
    pick=[i for i,n in zip(inds,near) if n]; ff=[hits[i][4]for i in pick if hits[i][4]!=None]
    nxt=float(np.median(ff))-cc if len(ff)>=max(2,.5*len(pick)) else ''
    scan=pick[int(np.argmin(abs(np.array([hits[i][:4]for i in pick])-np.array([aa,bb,cc,dd])[None,:]).sum(1)))]
    return dict(count=len(inds),near=len(pick),portion=round(len(pick)/len(band),3),
           scan=scan,a=aa,b=bb,c=cc,d=dd,
           dist=(cc+dd-aa-bb)/2,leading=cc-aa,trailing=dd-bb,gap=cc-bb,left=bb-aa,right=dd-cc,
           toNext=nxt,whiteness=round(light,2),contrast=round(light-dark,2))

def from_coords(img,line,u,x0,h,lo=.60,hi=.10,quant=.43):
    # Height from geometric line only. x0 is the sole anchor, not glyph width.
    x=np.arange(int(-1.45*h),int(4.5*h)+1,dtype=float)
    xx=np.rint(x0+x).astype(int);yy=np.arange(-int(np.floor(lo*h)),int(np.ceil(hi*h))+1)
    iy=np.rint(base(line,xx)).astype(int)[None,:]+yy[:,None]
    if np.min(iy)<0 or np.max(iy)>=img.shape[0] or np.min(xx)<0 or np.max(xx)>=img.shape[1]:return None
    band=img[iy,xx]
    m=measure(band,x,h,quant)
    if m is None:return
    m['origin']=x0;m['offset']=int(yy[m['scan']])
    m['rowpx']=int(round(base(line,x0)))+m['offset']
    return m
def collect(p,rows):
    d=data(p);W=d['words']; G=d['glyphs'];L=d['lines']
    wrow,wg,gg=index(d)
    with Image.open(photo(p)) as im:
        assert im.size==(d['width'],d['height'])
        img=np.asarray(im.getchannel('G'))
    items=[]
    for row in rows:
        k=int(row['idx']);g=G[k]; wi=g[0];w=W[wi];i=w[1];line=L[i];idg=wg[wi]
        if len(idg)<2 or not checkb(line):continue
        other=G[idg[1]]
        norm=float(row['H']);x=int(row['x0'])
        second=other[2][0] if other[2] else None
        a=dict(p=p,q=d['quire'],sheet=d['bifolio'],hand=d['hand'],line=row['line'],id=w[0],word=w[3],
               key=w[3][2:],bit=int(g[1]=='sh'),h=norm,idx=k,x=x,y=round(base(line,x),2),
               width=int(row['x1'])-x,order=row['j'],n=len(wrow[i]),nxt=other[1],nxtT=other[3],
               offset_next=second-x if second else '',nxtwidth=other[2][2]-second if second else '',
               prev=row['prev'],next=row['next'],gapPrev=row['bwd'])
        variants=[('main',x,.60,.10,.43),('low',x,.43,.20,.43),('threshold',x,.60,.10,.57),
                  ('left',x-round(norm*.25),.60,.10,.43),('right',x+round(norm*.25),.60,.10,.43)]
        if second is not None:variants.append(('behind',second-round(2.56*norm),.60,.10,.43))
        if row['bwd']!='' and 0<float(row['bwd'])<3.6*norm:
            variants.append(('ahead',x-int(row['bwd'])+round(1.33*norm),.60,.10,.43))
        for mode,origin,lo,hi,quant in variants:
            m=from_coords(img,line,k,origin,norm,lo,hi,quant)
            if m:
                items.append(dict(**a,mode=mode,**m))
    return items
def run(tag='pilot'):
    rows=read('geometry/windows.tsv')
    todo=defaultdict(list)
    for r in rows:
        if mixdev(r['q'])!=tag or not r['H'] or r['matched']!='1' or r['initial']!='1' or not r['word'][2:] or r['picture']!='1':continue
        todo[r['page']].append(r)
    print(tag,sum(map(len,todo.values())),flush=True)
    results=[z for p,rr in todo.items() for z in collect(p,rr)]
    tsv('geometry/base_'+tag+'.tsv',results)
    for mode,c in Counter(row['mode']for row in results).items():print(mode,c)
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'pilot')
