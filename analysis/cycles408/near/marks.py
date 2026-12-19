"""Reference viewports for the 24 radial/border captions and 17 text rays."""
from points import *
TOP_R=[[581,224],[735,253],[854,353],[930,529],[925,715],[800,862],[587,950],[400,918],[253,789],[222,597],[255,412],[390,277]]
TOP_V=[[225,247],[361,136],[564,64],[793,79],[1001,183],[1141,365],[1127,980],[972,1145],[755,1245],[530,1246],[309,1145],[150,976]]
BIG_R=[[469,217],[658,202],[813,271],[887,424,946,420],[938,606,988,616],[866,776,914,831],[709,903,727,971],[500,936,483,990],[340,851,294,901],[239,693,189,707],[242,515,199,499],[317,353,275,311]]
BIG_V=[[354,494,260,456,199,412],[438,391,375,339,323,257],[511,251,511,157],[644,286,664,167],[797,270,841,180],[918,344,998,297],[972,537,1041,493,1115,481],[1064,721,1145,719],[1069,888],[919,1003,968,1062],[791,1059,821,1139],[631,1011,624,1124],[469,1046,455,1137],[388,958,346,994,298,1049],[377,804,309,866,239,909,190,916],[221,770,156,776],[266,620,173,621]]
SPANS=[[423,590,150,512],[477,502,250,327],[536,467,443,242],[605,427,583,194],[685,426,781,105],[770,457,903,262],[874,503,1100,347],[854,630,1178,644],[853,730,1157,816],[831,812,1041,996],[761,847,916,1113],[688,889,739,1195],[593,885,518,1194],[522,844,391,1073],[463,806,230,1010],[445,727,223,824],[422,676,261,709]]
# Last-to-first sector on the verso has two stars. Three visibly pigmented
# stars near the SW arc are marked independently of the computation.
GREEN={(13,1),(15,2),(17,1)}
C2=np.array([3676.,1510.])+np.array([14.,12.])/.49
ZR=1.42;ZV=1.34;ZS=.88
# id x y rotation scale
R=[[194,1306,1144,269.8,1.42],[194,1620,1203,243.9,1.42],[194,1863,1407,218.4,1.42],[194,2018,1766,186.7,1.42],[194,2008,2146,157.2,1.42],[194,1753,2446,127,1.42],[194,1318,2626,91.1,1.42],[194,937,2560,422.7,1.42],[194,637,2297,393.8,1.42],[194,573,1905,364.3,1.42],[194,641,1528,334.1,1.42],[194,916,1252,303,1.42]]
V=[[195,2837,704,46.2,1.34],[195,3115,477,29.2,1.34],[195,3529,330,8.3,1.34],[195,3996,361,-14,1.34],[195,4421,573,-36.7,1.34],[195,4707,945,-59.5,1.34],[195,4678,2200,-124.4,1.34],[195,4362,2537,-146.7,1.34],[195,3919,2741,-169.9,1.34],[195,3460,2743,168.5,1.34],[195,3009,2537,145.2,1.34],[195,2684,2192,122.8,1.34]]
S=[[195,2963,1324,164.1,0.88],[195,3120,1046,142.4,0.88],[195,3377,923,112.5,0.88],[195,3590,833,95.4,0.88],[195,3874,742,73.3,0.88],[195,4085,933,55.7,0.88],[195,4392,1067,34.6,0.88],[195,4452,1500,-2.5,0.88],[195,4429,1777,-15.8,0.88],[195,4288,2045,-41.2,0.88],[195,4089,2200,-59.8,0.88],[195,3834,2326,-80.5,0.88],[195,3512,2321,-103.6,0.88],[195,3310,2156,-119.8,0.88],[195,3085,2053,-138.8,0.88],[195,3060,1782,-156.4,0.88],[195,3075,1613,-168.4,0.88]]
RC=[
 (1,145,68,371),(0,143,67,342),(8,124,68,371),(9,154,28,238,239,395),(16,137,54,399),
 (-12,149,2,240,244,444),(9,166,12,200,203,423),(11,166,24,416),(10,150,45,399),(1,129,22,242,244,392),
 (-1,145,32,248,252,408),(12,150,58,397)]
VC=[
 (36,151,101,338),(7,139,124,366),(18,121,97,256,257,366),(1,103,79,197,198,428),(0,144,86,215,216,372),
 (19,126,76,395),(11,141,82,371),(-4,126,89,383),(18,121,75,367),(-5,116,72,389),(20,122,67,366),
 (10,122,81,193,194,373)]
SC=[
 (10,137,67,270,272,478,479,601),(20,139,70,258,260,445,448,591),
 (6,133,119,361,378,557),(23,139,106,316,329,550),(14,134,11,180,181,377,380,504,506,640),
 (18,127,95,307,317,404,412,559),(8,152,36,264,268,374,377,515,517,587),
 (17,133,27,191,194,393,394,483,485,634),(8,140,42,164,170,258,259,378,381,523,525,627),
 (12,136,62,227,229,307,313,418,422,607),(16,130,42,195,199,369,370,566,568,611),
 (15,133,35,201,214,397,403,616),(20,137,27,140,143,256,264,503,507,633),
 (12,128,75,212,228,404,409,456,458,587),(12,136,42,306,330,455,459,626),
 (12,114,106,351,355,437,438,566),(21,136,177,304,311,491)]
def point(i):
    if i==194:return [194,*C1,0,.49,1160,1140]
    return [195,3676,1510,0,.49,1272,1284]
def refs():
    for name,k,kind,src,spec,w,h in [('f67r1',8,'caption',R,RC,434,158),('f67v1',1,'edge',V,VC,476,143),('f67v1',13,'ray',S,SC,652,167)]:
        for idx,(item,params) in enumerate(zip(src,spec,strict=True)):
            a,b,*pairs=params
            assert len(pairs)%2==0
            yield name+'.'+str(k+idx),kind,idx+1,[*item,w,h],a,b,list(zip(pairs[::2],pairs[1::2]))
def rec(v,l,r,t,b):
    im,x,y,a,z,w,h=v
    px,py=physical(v,(l+r)*.5,(t+b)*.5)
    wx=math.ceil((r-l)/z);hy=math.ceil((b-t)/z)
    s=abs(math.sin(math.radians(a)));c=abs(math.cos(math.radians(a)))
    u=(c*wx+s*hy)*.5;v0=(s*wx+c*hy)*.5
    return [im,round(px),round(py),round((a+180)%360-180,4),wx,hy,math.floor(px-u),math.floor(py-v0),math.ceil(px+u),math.ceil(py+v0)]
def words():
    d={k:z for k,t,u,v,b,z in json.loads((N.parent/'concordance.json').read_text())['rows'] if k.startswith(('f67r1.','f67v1.'))}
    out=[];lines=[];source={ed:data(ed) for ed in ('ZL','IT')}
    for name,kind,n,v,t,b,pairs in refs():
        assert len(pairs)==len(d[name]),(name,pairs,d[name])
        im,x,y,a,z,_,_=v
        c=C1 if im==194 else C2
        entire=rec(v,pairs[0][0],pairs[-1][1],t,b)
        u,w=entire[1:3];theta,r=degrees(u,w,(c,np.eye(2)))
        lines.append([name,kind,n,*entire[:6],theta,r,*[source[ed][name][1] for ed in source]])
        for j,((l,r),(token,_,prior)) in enumerate(zip(pairs,d[name]),1):
            rect=rec(v,l,r,t,b)
            dx=dy=''
            if prior:
                xl,yt,xr,yb=prior
                x0=(xl+xr)*.5-rect[1]
                y0=(yt+yb)*.5-rect[2]
                aa=math.radians(a)
                dx=np.cos(aa)*x0-np.sin(aa)*y0
                dy=np.cos(aa)*y0+np.sin(aa)*x0
            out.append([name,j,token,*rect,int(bool(prior)),l,r,t,b,dx,dy])
    tbl('frames','locus group normalized image x y angle width height x0 y0 x1 y1 prior left right top bottom prior_dx prior_dy',out)
    tbl('pointers','locus group normalized image x y angle width height x0 y0 x1 y1 prior',[q[:14] for q in out])
    tbl('loci','locus kind i image x y angle width height theta radius ZL IT',lines)
    bad=[(z[0],z[1]) for z in out if z[13] and (abs(z[-2])*2>z[7] or abs(z[-1])*2>z[8])]
    print('groups',len(out),'missing',sum(not z[13] for z in out),'beyond',len(bad),bad)
def bodies():
    planets=[];spans=[]
    for s,book in ((194,BIG_R),(195,BIG_V)):
        c=C1 if s==194 else C2
        for j,bodies in enumerate(book,1):
            for k,(u,v) in enumerate(zip(bodies[::2],bodies[1::2]),1):
                x,y=physical(point(s),u,v)
                t,r=degrees(x,y,(c,np.eye(2)))
                planets.append([s,j,k,x,y,t,r,int(s==195 and (j,k) in GREEN)])
    tbl('large','image slot k x y theta radius special',planets)
    assert len(planets)==60 and len([z for z in planets if z[0]==195])==39
    for j,(u,v,s,t) in enumerate(SPANS,1):
        a,b=physical(point(195),u,v)
        x,y=physical(point(195),s,t)
        q1,r1=degrees(a,b,(C2,np.eye(2)));q2,r2=degrees(x,y,(C2,np.eye(2)))
        spans.append([j,j+12,a,b,x,y,q1,r1,q2,r2])
    tbl('rays','id number x1 y1 x2 y2 first r1 last r2',spans)
if __name__=='__main__':words();bodies()

