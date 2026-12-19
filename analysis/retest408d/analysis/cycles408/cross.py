"""Location and visibility of the elevated crossing on f116v. No character recognition."""
import numpy as np
from PIL import Image
from core import B,read,write
from margins import spectral
from ascender import band,bands
# Nominal centres were read manually from the three available pictures.
refs={
'Yale':[(744,486),(985,463),(1208,444),(1386,452),(1539,444),(1667,409),(1774,442),
        (1486,359),(1479,441),(1081,463),(1306,450),(1614,446)],
'RIT':[(2743,1187),(3200,1161),(3631,1140),(3965,1166),(4254,1161),(4499,1106),(4697,1177),
       (4174,1003),(4137,1154),(3388,1161),(3810,1161),(4385,1175)]}
names=['after_six','after_marix','after_morix','after_vix','after_abta','above_ma','end',
       'te_first','abta_third','morix_o','vix_second','ma_m']
# Reader image ids, photograph scale relative to RIT. No scaling of pixel data.
def photos():
    path=B/next(r['path'] for r in read('images.tsv') if r['image']=='1006277')
    with Image.open(path) as im:yield 'Yale',.53,refs['Yale'],np.asarray(im.getchannel('G'))
    for i,rec in enumerate(spectral().values()):
        with Image.open(B/rec[0]) as im:
            layer=np.asarray(im.getchannel('G'))
            assert im.getexif().get(274,1)==(3,1)[i]
            if i==0:layer=layer[::-1,::-1]
            yield ('PSC','PCA')[i],1,refs['RIT'],layer
def profiles(a,s,xs,ys,mode,length,locked=None):
    # For 4 paths and straight slopes find mean contrast with flanks on either side.
    slopes=np.linspace(-.30,.30,13) if mode=='V' else np.linspace(-.20,.20,9)
    if locked is not None:slopes=np.array([locked])
    z=np.arange(round(6*s),round(length*s)+1)
    z=np.r_[-z,z][None,:,None]
    u=np.arange(-round(2*s),round(2*s)+1)
    # Centre and two equally wide reference bands
    ds=np.r_[u,u+round(13*s),u-round(13*s)]
    idx=np.round(z*slopes[:,None,None]).astype(int)+ds
    sign=1 if mode=='V' else 0
    xx,yy=(idx,z) if sign else (z,idx)
    # Vectorization over angles and centre grid for sets of plausible crossings
    vals=a[ys[:,None,None,None]+yy,xs[:,None,None,None]+xx].astype(float)
    v=vals.reshape(len(xs),len(slopes),2,-1,3,len(u)).mean((-1,-3))
    bg=v[:,:,:,1:].mean(-1)
    c=(bg-v[:,:,:,0])/np.maximum(bg,1)
    winners=(c.mean(-1)+np.minimum(c[:,:,0],c[:,:,1])).argmax(axis=1)
    return c[np.arange(len(xs)),winners,:],slopes[winners]
def fit(a,s,x0,y0,L):
    d=round(7*s)
    xs,ys=np.meshgrid(np.arange(x0-d,x0+d+1),np.arange(y0-d,y0+d+1))
    xs=xs.ravel();ys=ys.ravel()
    v,sv=profiles(a,s,xs,ys,'V',L);h,sh=profiles(a,s,xs,ys,'H',L)
    m=np.hstack([v,h])
    win=np.argmax(m.mean(-1)+m.min(-1))
    return (int(xs[win]),int(ys[win]),sv[win],sh[win],m[win].min(),m[win].mean(),*m[win])
def sample_ext(a,x,y,sv,s,y0):
    # Along the vertical, evaluate narrow strip against symmetric flanks. y0 in native pixels.
    t=np.arange(y+round(6*s),round(y0+15*s))
    if not len(t):return []
    pos=np.rint(x+(t-y)*sv).astype(int)
    q=np.arange(-round(2*s),round(2*s)+1)[None,:]+pos[:,None]
    centred=a[t[:,None],q].astype(float).mean(1)
    l=a[t[:,None],q-round(s*13)].astype(float).mean(1)
    r=a[t[:,None],q+round(s*13)].astype(float).mean(1)
    return [(yy,(b-c)/b) for yy,b,c in zip(t,(l+r)/2,centred)]
def calc():
    out=[];comp=[];raw=[];ext=[];seq={}
    for source,s,xy,a in photos():
        for L in (17,22,27):
            tests=[fit(a,s,x,y,L) for x,y in xy]
            x,y,v,h,*_=tests[5]
            x1,y1=tests[4][:2];x2,y2=tests[6][:2]
            base=y1+(x-x1)*(y2-y1)/(x2-x1)
            for k,(seed,row) in enumerate(zip(xy,tests)):
                kind='target' if k==5 else 'divider' if k<7 else 'letter'
                out.append((source,L,kind,names[k],*seed,*row))
            sc=lambda i:[row[4] for k,row in enumerate(tests) if k in i]
            div=sc([0,1,2,3,4,6]);letters=sc(range(7,len(xy)))
            comp.append((source,L,x,y,base,(base-y)/s,min(div),max(div),tests[5][4],
                min(letters),max(letters),sum(t>=tests[5][4] for t in letters)))
            if L==22:
                seq[source]=(x,y,v,s,base,h)
                for yy,c in sample_ext(a,x,y,v,s,base):ext.append([source,yy,int(round((yy-y)/s)),c])
    X,Y,V,S,T,H=seq['PSC']
    for b in bands:
        a=band(b)
        for yy,c in sample_ext(a,X-2440,Y-845,V,S,T-845):ext.append([str(b),yy+845,yy+845-Y,c])
        # Restricted positive lengths along horizontal due to the right boundary of the saved raw image.
        x=X-2440;y=Y-845
        assert x+15<a.shape[1]
        for mode in ('V','H'):
            for r in (15,):
                score,sl=profiles(a,1,np.array([x]),np.array([y]),mode,r,V if mode=='V' else H)
                raw.append([b,mode,X,Y,r,sl[0],*score[0]])
    write('cross_points.tsv','source reach type point x0 y0 x y slopeV slopeH minimum mean up down left right',out)
    write('cross_summary.tsv','source reach x y level above_RIT min_cross max_cross above_ma min_letter max_letter as_good',comp)
    write('cross_raw.tsv','channel direction x y reach slope top_or_left bottom_or_right',raw)
    write('cross_vertical.tsv','source y below_RIT contrast',ext)
    tab=[]
    for src in dict.fromkeys(r[0] for r in ext):
        scores=[np.mean([v for s,y,t,v in ext if s==src and a<=t<b]) for a,b in [(6,20),(20,35),(35,50),(50,65),(65,80)]]
        tab.append([src,*scores])
    write('cross_path.tsv','source from6_19 from20_34 from35_49 from50_64 from65_79',tab)
if __name__=='__main__':calc()
