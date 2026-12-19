"""Which marked positions have an ink junction about the size of the 80
separate stars? Inspect every high local maximum, not only selected marks."""
from through import *
Z0=(6250,1100)
def field():
    im=load(197)[1100:2310,6250:7460].astype('d')
    red,green,blue=im.transpose(2,0,1)
    bg=smooth(np.clip(green,147,210),23)+5
    # Exclude blue, retain relatively dark brown ink and outlines.
    br=np.clip((red-blue-4)/21,0,1)
    v=np.clip((bg-green-15)/49,0,1)
    return smooth(br*v,1)
def radial(q):
    yy,xx=np.mgrid[:q.shape[0],:q.shape[1]]
    return np.hypot(xx+Z0[0]-C[0],yy+Z0[1]-C[1])
def seed(k=0):
    aa=[r for r in anchors() if r[1]=='small']
    a=np.array([[q[4],q[5]] for q in aa])
    xy=np.rint(a-Z0).astype(int)
    g=np.array([int(q[2]) for q in aa])
    ok=np.array([q[6]=='clear' for q in aa])
    train=(g>8) if k==1 else (g<=8)
    return aa,xy,g,ok,train
def select(field,xy,radius):
    y,x=np.mgrid[-radius:radius+1,-radius:radius+1]
    return field[xy[:,1,None,None]+y,xy[:,0,None,None]+x]
def move(xy,field,d):
    y,x=np.mgrid[-d:d+1,-d:d+1]
    q=select(field,xy,d)
    q[:,x*x+y*y>d*d]=-2
    v=q.reshape(len(q),-1)
    loc=v.argmax(1)
    return xy+np.column_stack([x.ravel()[loc],y.ravel()[loc]]),v.max(1)
def score(field,train,k):
    keep=field.copy()
    K=select(field,train,k).mean(0)
    # Use only the training points to improve centring.
    val=ncc(K,keep)
    def expand(z):return np.pad(z,k,constant_values=-1)
    mid,sc=move(train,expand(val),5)
    return expand(ncc(select(field,mid,k).mean(0),keep))
def detect(q,thr,d=20):
    y,x=(q>=thr).nonzero()
    good=np.ones(len(x),dtype=bool)
    data=[]
    for i in np.argsort(-q[y,x],kind='stable'):
        if not good[i]:continue
        data.append([x[i],y[i],q[y[i],x[i]]])
        good[((x-x[i])**2+(y-y[i])**2)<d*d]=False
    return np.array(data)
def evaluate():
    surface=field()
    yy,xx=np.mgrid[:surface.shape[0],:surface.shape[1]]
    rad=radial(surface)
    theta=(where(np.array([xx+Z0[0]-C[0],yy+Z0[1]-C[1]]).transpose(1,2,0))-284)%360
    hist=[];found=[];grades=[]
    for k in [21,15,28]:
        r=surface*0-2
        for h in range(2):
            aa,xy,g,ok,train=seed(h)
            q=score(surface,xy[ok&train],k)
            w=(theta<180) if h==1 else (theta>=180)
            r[w]=q[w]
        # Verify partition around 284 deg. A few borderline positions need a different split.
        use=np.fmod(theta[xy[:,1],xy[:,0]]+360,360)<180
        assert (use==(g<=8)).all(),g[use!=(g<=8)]
        peaks,s=move(xy,r,6)
        for (x,y),q,t in zip(peaks,s,aa):hist.append([k,t[0],t[6],x+Z0[0],y+Z0[1],q])
        r[(rad<190)|(rad>549)]=-2
        print(k,np.round(np.quantile(s[ok],[0,.1,.25,.5,.75,.9,1]),2),np.round(s[~ok],2))
        candidates=detect(r,.40)
        for j,(x,y,q) in enumerate(candidates,1):
            diff=np.linalg.norm(xy-[x,y],axis=1)
            t=aa[diff.argmin()]
            found.append([k,j,int(x)+Z0[0],int(y)+Z0[1],q,t[0],diff.min(),t[6] if diff.min()<=9 else 'other'])
        for level in [.70,.65,.6,.55,.50,.45,.40]:
            chosen=candidates[candidates[:,2]>=level]
            near=np.linalg.norm(chosen[:,None,:2]-xy[None],axis=2)
            hits=near.min(0)<=9
            new=near.min(1)>9
            ids=[t[0] for t,yes in zip(aa,hits) if yes and t[6]!='clear']
            grades.append([k,level,len(chosen),sum(hits&ok),' '.join(ids),sum(new)])
    table('junction','radius id status x y score',hist)
    table('centres','radius order x y score nearest distance status',found)
    table('recovery','radius threshold selected clear uncertain other',grades)
if __name__=='__main__':evaluate()
