"""Compare coloured disks to captions, quantify dark ink and vertical gaps.
No glyph classification. The metric is brightness contrast, not pigment identity.
"""
from layout import *
from functools import lru_cache
@lru_cache(None)
def geometry(i):
    _,_,x,y,a,z,w,h=list(views())[i-1]
    c=np.cos(np.deg2rad(a));s=np.sin(np.deg2rad(a))
    return x,y,c,s,z,w,h
def mapxy(i,u,v):
    x,y,c,s,z,w,h=geometry(i)
    return x+(c*(u-w/2)+s*(v-h/2))/z,y+(c*(v-h/2)-s*(u-w/2))/z
def coords(i,u,v):
    p,q=mapxy(i,u,v)
    return np.array([sample(component,p,q) for component in RGB])
def paint():
    out=[];tests=[]
    for i,(x,y) in enumerate(FACES,1):
        d=np.arange(-56,57)
        u,v=np.meshgrid(d,d)
        r=np.hypot(u,v)
        z=coords(i,x+u,y+v)
        bg=np.median(z[:,(r>=46)&(abs(v)<15)],1)
        for off in (-5,0,5):
            for ride in (-5,0,5):
                for outer in (24,28,32):
                    ix=(np.hypot(u-off,v-ride)<outer)&(u-off<-11)
                    ink=np.median(z[:,ix],1)
                    a,b,c=(ink-bg)
                    rg=a-b
                    # Simple division in the red-green contrast. Verify
                    # sensitivity to both threshold and window location.
                    tests.append([i,off,ride,outer,*ink,*bg,rg,b-c,a-c,*[int(rg>cut) for cut in (20,30,40)]])
                    if (off,ride,outer)==(0,0,28):
                        xx,yy=mapxy(i,x,y)
                        theta,rad=degrees(xx,yy,sector_model(0))
                        out.append([i,x,y,round(xx),round(yy),theta,rad,rg,b-c,a-c,int(rg>30),heads[i-1]])
    table('paint','id xshift yshift radius R G B r0 g0 b0 rg gb rb cut20 cut30 cut40',tests)
    table('faces','id u v x y angle radius red_green green_blue red_blue red caption',out)
    print('rg',' '.join('%d:%.1f'%(z[0],z[7]) for z in out))
    print('face colours',''.join(str(z[-2]) for z in out),sum(z[-2] for z in out))
    alts=np.array([z[-3:] for z in tests]).reshape(12,-1)
    print('consistent 20..40',sum(alts.min(1)==alts.max(1)))
    return out
def measured():
    out=[];headscores=[];sep=[];levels=[]
    radius=sector_model()
    for i in range(1,13):
        d=[]
        a=lines(i)
        sector=[]
        for j,k in enumerate(a):
            t,b,*cut=CARDS[k]
            l=cut[0][0];r=cut[-1][1]
            u,v=np.meshgrid(np.arange(l-25,r+25),np.arange(t-25,b+25))
            x,y=mapxy(i,u,v)
            G=sample(RGB[1],x,y)
            dark=box(G,16)-box(G,1)
            inside=(u>=l)&(u<r)&(v>=t)&(v<b)
            u=u[inside];v=v[inside];dark=dark[inside]
            p=(dark-10).clip(0,33)
            assert p.sum()>0
            mx,my=np.average(u,weights=p),np.average(v,weights=p)
            theta,R=degrees(x[inside],y[inside],radius)
            meanR=np.average(R,weights=p)
            sy=np.average((v-my)**2,weights=p)**.5
            value=float(np.percentile(dark,99))
            ink=float(np.sum(p>=9)/(r-l))
            near=float(np.mean(np.sort(dark)[-60:]))
            group='red' if k==i else 'face' if k==i+51 else 'between' if k in heads else 'body'
            n=len(cut);face=FACES[i-1]
            # Capture ends without changing the line's centre. Each half
            # contains 50% of the frame's physical width.
            vals=[np.percentile(dark[op],99) for op in (u<(l+r)/2,u>=(l+r)/2)]
            out.append([i,k,group,n,l,r,t,b,mx,my,meanR,sy,ink,value,near,*vals,face[1]-my,mx-face[0]])
            if group not in ('body','between'):continue
            sector.append(out[-1])
            if d:sep.append([i,k,group,my-d[-1][0],d[-1][1]-meanR])
            d.append((my,meanR))
        y=FACES[i-1][1];x=FACES[i-1][0]
        ln=sector[-1]
        allbody=[z for z in sector if z[2]=='body']
        levels.append([i,int(heads[i-1]>0),len(allbody),len(sector),ln[1],y-ln[9],abs(ln[8]-x),ln[9]-sector[-2][9],
                       y-allbody[-1][9],np.mean([z[13] for z in allbody]),ln[13],sum(z[3] for z in allbody)])
        if heads[i-1]:
            avg=np.mean([q[13] for q in allbody])
            headscores.append([i,ln[1],ln[13],avg,ln[13]-avg,ln[8]-x,y-ln[9]])
    table('strokes','id number class n left right top bottom center_u center_v radius sd_v ink q99 peak qleft qright to_disk dx',out)
    table('spacing','id number class dy dr',sep)
    table('upper','id number q99 body delta x y',headscores)
    table('levels','id has body total last last_gap side line_gap room body_contrast last_contrast words',levels)
    for n in [0,1]:
        arr=[s for s in levels if s[1]==n]
        print(n,'last distance',np.round([s[5] for s in arr]),'space',np.round([s[8] for s in arr]),'contrast',np.round([s[10] for s in arr],1))
def main():
    global RGB
    RGB=photo().transpose(2,0,1)
    paint();measured()
if __name__=='__main__':main()
