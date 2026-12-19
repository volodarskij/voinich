"""Numerical reads at existing landmark and registration coordinates, no new picture."""
from endshape import *
import hashlib,sys
bands=[1,4,6,7,15]
S=B.parent/'stage34/samples'
F=B.parent/'editor5'
def f1geometry():
    pts=np.array([[float(r[k]) for k in ('x','y','Y','X')] for r in read(F/'output/msi_registration.tsv') if r['used']=='1'])
    pts[:,2]=6131-pts[:,2]
    # Local affine regression with iterated outlier weights.
    def prediction(x,y,skip=-1):
        col=np.column_stack([pts[:,:2]-[x,y],np.ones(len(pts))])
        dist2=np.sum(col[:,:2]**2,1)
        w0=np.exp(-.5*dist2/300**2)
        if skip!=-1:w0[skip]=0
        w=w0
        for _ in range(5):
            mat=np.linalg.lstsq(col*w[:,None]**.5,pts[:,2:]*w[:,None]**.5,rcond=None)[0]
            r2=np.sum((pts[:,2:]-col@mat)**2,axis=1)
            w=w0/(1+r2/25)
        return mat
    tests=[]
    for j,(x,y,X,Y) in enumerate(pts):
        u,v=prediction(x,y,j)[2]
        tests.append((x,y,X,Y,u,v,np.hypot(u-X,v-Y)))
    write('sensor_controls.tsv','x y X Y predictX predictY distance',tests)
    out=[]
    for j,r in enumerate(read('strokes.tsv')):
        if r['page']!='f1r' or r['used']!='1':continue
        x,y,s=map(float,(r['x'],r['y'],r['size']))
        z=prediction(x,y)
        out.append((j,r['word'],r['label'],r['next'],x,y,s,*z.ravel()))
    return out
def grid(xy,size,mat,n=28):
    a=(np.arange(n)-(n-1)/2)*1.4*size/n
    xx,yy=np.meshgrid(a,a)
    coord=np.stack([xx,yy],axis=2)@mat+xy
    return np.rint(coord).astype(int).transpose(2,0,1)
def f1positions():
    g=f1geometry()
    write('sensor_points.tsv','index word value next x y size dXdx dYdx dXdy dYdy X Y',g)
    return np.stack([grid(r[-2:],r[6],np.reshape(r[7:11],(2,2))) for r in g]).transpose(1,0,2,3)
def first():
    X,Y=f1positions()
    vals=[]
    for b in bands:
        r=next(r for r in read(F/'output/msi_hash.tsv') if int(r['band'])==b)
        p=F/'input/raw'/r['file']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        with Image.open(p) as im:arr=np.asarray(im)
        assert arr.dtype==np.uint16 and arr.shape==(6132,8176)
        vals.append(arr[6131-X,Y]);del arr
    return np.stack(vals)
def last():
    xy=[]
    for j,(x,y,s) in enumerate([(2561,1366,38),(2649,1358,41)]):
        for dx,dy,k,t in product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6]):
            cs=cos(radians(t));sn=sin(radians(t))
            xy.append(grid([x-2440+dx*s,y-845+dy*s],s*k,np.array([[cs,-sn],[sn,cs]])))
    X,Y=np.stack(xy).transpose(1,0,2,3)
    vals=[]
    for b in bands:
        r=next(r for r in read(S/'extract.tsv') if '116v' in r['file'] and ('_%03d_F'%b) in r['file'] and r['part']=='top')
        with np.load(S/('116v_%03d.npz'%b)) as f:arr=f['top']
        assert hashlib.sha256(arr.astype('<u2').tobytes()).hexdigest()==r['array_sha256']
        vals.append(arr[Y,X])
    return np.stack(vals)
def plain():
    f=list(frames())
    path={pg:B/r['path'] for r in read('images.tsv') for pg in r['pages'].split()}
    values=[];old=''
    for i,(pg,w,idx,h,*_) in enumerate(f):
        if pg!=old:im=np.asarray(Image.open(path[pg]));old=pg
        pts=[tuple(float(r[k]) for k in ('x','y','size','angle')) for r in read('end_disturb.tsv') if r['excluded']=='0' and int(r['j'])==i]
        assert len(pts)==81
        values.append(sample(im,*zip(*pts)))
    return np.array(values)
def main(fresh=False):
    file=B/'sensor_values.npz'
    if fresh or not file.exists():
        a=first();b=last()
        if file.exists():
            previous=np.load(file)
            assert np.array_equal(a,previous['first']) and np.array_equal(b,previous['last'])
        else:np.savez_compressed(file,first=a,last=b)
    x,y=f1positions()
    z=np.load(file);a=z['first'];b=z['last']
    assert a.shape==(5,len(x),28,28) and b.shape==(5,162,28,28)
    print(a.shape,b.shape)
    for n,r in enumerate(a):
        vec=np.load(cache)['x'][[int(r['index']) for r in read('sensor_points.tsv')]]
        corr=[np.corrcoef(u.flat,v.flat)[0,1] for u,v in zip(r,vec)]
        print(bands[n],np.percentile(corr,[10,50,90]))
    np.savez(B/'plain_test.npz',p=plain())
if __name__=='__main__':main('--extract' in sys.argv)
