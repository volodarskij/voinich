"""The second literal pchod, f68r3.7. Probe after recording PCHOD.md."""
from marks import *
from geometry67 import wrap
Q=[[196,5439,1191,-50.19,0.68],[196,6023,1059,-95.65,0.68],[196,6571,1382,-140.86,0.68],[196,6652,1860,-179.69,0.68],[196,6350,2405,129.64,0.68],[196,5790,2511,84,0.68],[196,5275,2204,36.02,0.68],[196,5179,1751,-0.51,0.68]]
RO=[[325,230,540,488],[690,128,655,482],[1021,337,774,538],[1118,633,744,635],[923,998,691,718],[557,1087,596,716],[224,878,506,673],[156,588,495,591]]
CV=[196,5910,1794,0,.411,1252,1214]
W=[
 (39,133,54,170,174,248,251,318,319,489,494,629),
 (31,128,40,181,189,318,321,462,466,541,545,648),
 (35,137,64,142,143,232,231,324,326,426,428,606),
 (19,136,28,144,145,272,278,401,404,461,463,538,540,663),
 (29,132,31,204,205,296,297,390,392,509,510,661),
 (21,145,18,168,173,319,323,438,442,518,519,547,548,671),
 (31,136,48,189,192,310,313,398,399,541,543,645),
 (31,148,52,157,160,287,288,405,410,514,518,650)]
VERTS=[
 (5660,1128,.68,[(112,202),(211,162),(335,108),(454,81),(192,278),(319,225),(446,200),(275,330),
                  (384,306),(497,278),(295,414),(406,393),(494,360),(362,459),(466,448),(436,548)]),
 (6634,1447,.60,[(475,234),(391,261),(276,345),(351,345),(427,343),(518,342),(225,417),(174,451),
                  (295,444),(374,438),(452,435),(548,426),(104,494),(186,522),(235,496),(315,516),(405,511),(503,521)]),
 (6150,2553,.61,[(219,88),(210,201),(292,173),(186,318),(277,302),(359,257),(168,451),(258,424),(364,403),
                  (446,339),(161,563),(273,550),(379,529),(485,475)]),
 (5200,2071,.66,[(108,215),(230,187),(337,207),(452,203),(567,224),(133,336),(236,296),(346,306),(456,301),
                  (264,410),(154,471)])]
C3=np.array(physical(CV,635,610))
def all_s():
    out=[]
    for j,(x,y,z,ps) in enumerate(VERTS,1):
        for k,(u,v) in enumerate(ps,1):
            xx,yy=physical([196,x,y,0,z,648,650],u,v)
            t,r=degrees(xx,yy,(C3,np.eye(2)))
            out.append([j,k,xx,yy,t,r,int((j,k)==(2,7))])
    tbl('dense','block i x y angle radius fold',out)
def views():
    for k,item in enumerate(Q,2):
        t,b,*p=W[k-2]
        yield k,[*item,692,171],t,b,list(zip(p[::2],p[1::2]))
def group_table(regions):
    d={k:z for k,t,u,v,b,z in json.loads((N.parent/'concordance.json').read_text())['rows'] if k.startswith('f68r3.')}
    out=[];whole=[]
    for k,v,t,b,pairs in regions:
        name=f'f68r3.{k}'
        assert len(pairs)==len(d[name]),name
        for j,((l,r),(token,_,prior)) in enumerate(zip(pairs,d[name]),1):
            rect=rec(v,l,r,t,b)
            out.append([name,j,token,*rect,int(bool(prior))])
        rect=rec(v,pairs[0][0],pairs[-1][1],t,b)
        whole.append([k,*rect[:6],len(pairs)])
    return out,whole
def models():
    from geometry67 import robust_circ
    im=photo(196)[:,:,1].astype(float)
    out=[]
    for k,r in enumerate([1250.,1310.,260.]):
        for d in (-8,0,8):
            t=np.arange(.5,360,2.)
            vals=robust_circ(im,t,(r+d,0.,0.),C3,32)
            out.append([k,d,*vals])
    tbl('r3_circles','ring delta radius x y cos2 sin2 n close median',out)
def versions():
    yield 'raw',(C3,np.eye(2))
    for k,q in enumerate(rr('r3_circles')):
        x,y,a,b,r=[float(q[c]) for c in ('x','y','cos2','sin2','radius')]
        yield 'fit'+str(k),(np.array([x,y]),np.array([[1+a/r,b/r],[b/r,1-a/r]]))
def measure():
    scores=[];which=[];marks=[]
    inc=np.arange(8)
    for name,g in versions():
        t=lambda x,y:degrees(x,y,g)[0]
        u=lambda a,b:t(*physical(CV,a,b))
        A=np.array([u(a,b) for a,b,x,y in RO])
        B=np.array([u(x,y) for a,b,x,y in RO])
        M=np.array([t(s[1],s[2]) for s in Q])
        # Exterior gap between the last token and the first, and near
        # the start of the corresponding word almost due west.
        out={'first':A,'middle':M,'last':B}
        for field,y in out.items():
            variants=[]
            for j in range(-1,8):
                mode='plain' if j<0 else 'merge'
                ref=inc*45 if j<0 else (inc+(inc>j)+.5*(inc==j))*40
                d=wrap(y-320-ref);z=np.std(d)
                assert np.ptp(d)<75
                rec0=[name,field,mode,0 if j<0 else j+2,320+d.mean(),z,max(abs(d-d.mean())),*list(d-d.mean())]
                scores.append(rec0)
                variants.append(rec0)
            q=variants[6]
            assert q[3]==7
            m=sorted(variants[1:],key=lambda v:v[5])
            which.append([name,field,variants[0][5],q[5],m.index(q)+1,m[0][3],m[0][5]])
            for f,a,b in [('boundary',109,541),('first',121,487),('end',100,582)]:
                delta=abs(wrap(y-u(a,b)))
                marks.append([name,field,f,u(a,b),delta.argmin()+2,delta.min(),delta[5],1+sum(delta<delta[5])])
    tbl('r3_models','geometry position scheme line phase rms extreme '+' '.join(['r'+str(i+2) for i in inc]),scores)
    tbl('r3_tests','geometry position regular pair rank best minimum',which)
    tbl('r3_cut','geometry position landmark angle nearest error distance rank',marks)
    print('equal',sum(q[2]<q[3] for q in which),len(which),'pair first',sum(q[4]==1 for q in which))
def main():
    all_s()
    pats,lines=group_table(views())
    tbl('r3_groups','locus group normalized image x y angle width height x0 y0 x1 y1 prior',pats)
    tbl('r3_loci','number image x y angle width height n',lines)
    models();measure()
if __name__=='__main__':main()

