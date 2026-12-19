"""View windows on each group. All coordinates on the supplied Yale image."""
from location import *
from spec import *
import math
def regions():
    words=records();views0=list(views())
    for i in range(1,24):
        if i<=20:
            _,_,X,Y,a,z,w,h=views0[i-1]
            seq=lines(i)
        else:
            k=i+51
            a=0.;z=1.;seq=[k]
        for k in seq:
            top,bot,*cut=(CARDS if i<=20 else ENDS)[k]
            assert len(cut)==len(words[k]),(i,k)
            c=abs(math.cos(math.radians(a)));s=abs(math.sin(math.radians(a)))
            for j,(left,right) in enumerate(cut,1):
                t,b=TIGHT.get((k,j),(top,bot))
                token,_,prior=words[k][j-1]
                x=(left+right)/2;y=(t+b)/2
                dx=dy=None
                if prior:
                    x0,y0,x1,y1=prior
                    u,v=(x0+x1)/2,(y0+y1)/2
                    if i<=20:u,v=unproject(i,u,v)
                    dx=(u-x)/z;dy=(v-y)/z
                if i<=20:x,y=project(i,x,y)
                x=round(x);y=round(y)
                w=math.ceil((right-left)/z);h=math.ceil((b-t)/z)
                d,e=(w*c+h*s)/2,(w*s+h*c)/2
                yield [f'f67r2.{k}',j,token,194,x,y,a,w,h,math.floor(x-d),math.floor(y-e),math.ceil(x+d),math.ceil(y+e),int(bool(prior)),i,left,right,t,b,dx if prior else '',dy if prior else '']
def main():
    r=list(regions())
    assert len(r)==190
    assert len(set((q[0],q[1]) for q in r))==len(r)
    assert all(q[9]>=0 and q[11]<=4972 and q[10]>=0 and q[12]<=3738 for q in r)
    print(len(r),sum(1 for q in r if not q[13]),'missing')
    table('frames','locus group normalized image x y angle width height x0 y0 x1 y1 prior view left right top bottom prior_dx prior_dy',r)
    table('pointers','locus group normalized image x y angle width height x0 y0 x1 y1 prior',[q[:14] for q in r])
    far=[(q[0],q[2],round(q[-2]),round(q[-1])) for q in r if q[13] and (abs(q[-2])>q[7]/2 or abs(q[-1])>q[8]/2)]
    print(len(far),far)
    v=records()
    locs=[]
    for i in range(1,21):
        for k in lines(i):
            g=[q for q in r if q[0]==f'f67r2.{k}']
            group=CARDS[k]
            top,bot,*cut=group
            u=(cut[0][0]+cut[-1][1])/2
            y=(top+bot)/2
            x0,y0=project(i,u,y)
            t,rad=degrees(x0,y0,sector_model(0))
            z=1.44 if i>12 else 1
            width=(cut[-1][1]-cut[0][0])/z
            category='red' if k<=12 else 'inner' if k>=64 else 'face' if k>=52 else 'between' if k in heads else 'body'
            locs.append([i,k,category,len(g),' '.join(q[2] for q in g),x0,y0,-angles[i-1],t,rad,width,(bot-top)/z,u,y])
    table('loci','view number class groups simplified x y angle theta r width height u v',locs)
if __name__=='__main__':main()
