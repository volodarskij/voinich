from regions import *
import itertools,time
from collections import defaultdict,Counter
# ISO distinct contour examples. Last value is the local contrast threshold.
MODELS={'c':[(33,12),(67,6)],'Y':[(17,12),(34,12),(51,12),(68,6)],'Q':[(14,12),(31,12),(65,12)],
        'x':[(6,12),(23,12),(40,12),(57,12)],
        'd':[(20,12),(37,12),(54,12)]}
CUTS=(6,9,12,16,22,32,45,65)
ASSIGN={'c':['f66r.37'],'Y':['f66r.38','f66r.42','f57v.4.26'],'Q':['f57v.5.18'],'x':['f66r.25','f66r.39','f66r.47'],'d':['f66r.21','f66r.27','f66r.34','f66r.49']}
def mv(v,j):
    k=int(np.floor(j));f=j-k
    h=(1-f)*np.roll(v,k,axis=1)+f*np.roll(v,k+1,axis=1)
    return h/np.linalg.norm(h)
def prototype(keys=MODELS,omit=0):
    a=field(187)
    vals={k:objects(a,k) for k in set(v for name in keys for j,v in MODELS[name])}
    proto={}
    for name in keys:
        example=[]
        for j,k in MODELS[name]:
            if j==omit:continue
            addr=f'f57v.3.{j}'
            ang=float(where[addr]['angle'])
            item=vals[k][candidates(vals[k],addr)[0]]
            example.append(mv(item[I:].reshape(NR,NA),ang*NA/360))
        proto[name]=np.mean(example,axis=0)
    return proto
def templates(proto,mirror):
    model=[]
    for tag,v in proto.items():
        w=v/np.linalg.norm(v)
        if mirror:w=w[:,(NA//2-np.arange(NA))%NA]
        model.extend(np.roll(w,-j,axis=1).ravel() for j in range(NA))
    return np.ascontiguousarray(model,dtype='float32')
def getscore(a,model):
    return (np.ascontiguousarray(a[:,I:])@model.T).reshape(len(a),-1,NA)
def adjust(tag,a,sizes=1):
    r=a[:,2];mass=a[:,3]
    if tag=='Q':
        ok=(r>=18)&(r<=52)&(mass>=450)&(mass<=5700)
    else:
        ok=(r>=7)&(r<=28)&(mass>=82)&(mass<=1850)
    return ok
def matches(page,cut,a,scores,keys,k=80):
    out=[]
    for i,tag in enumerate(keys):
        v=scores[:,i]
        j=np.argmax(v,1)
        pick=np.arange(len(a));scores1=v[pick,j];ix=np.where(adjust(tag,a))[0]
        if len(ix):
            order=ix[np.argsort(-scores1[ix],kind='stable')[:k]]
            out.extend((tag,page,cut,q,scores1[q],j[q]*360./NA,*a[q,:I]) for q in order)
    return out
def getpairs(page,cut,a,scores,mirror=False,k=80,physical=False):
    # Every pairing considered at common contrast, not necessarily maximum for each letter.
    sc=scores[:,0];sy=scores[:,1]
    viable=adjust('Y',a)
    ia=np.flatnonzero(viable&(sc.max(1)>=.54))
    ib=np.flatnonzero(viable&(sy.max(1)>=.54))
    if not len(ia) or not len(ib):return []
    # Spatial hashing. Maximum allowed separation is less than 200.
    grid=defaultdict(list)
    for i in ib:grid[(int(a[i,0])//200,int(a[i,1])//200)].append(i)
    p1=[];p2=[]
    for i in ia:
        x=int(a[i,0])//200;y=int(a[i,1])//200
        for dx,dy in itertools.product(range(-1,2),repeat=2):
            c=grid.get((x+dx,y+dy))
            if c:p1.extend([i]*len(c));p2.extend(c)
    if not p1:return []
    aa=np.array(p1);bb=np.array(p2)
    u=a[bb,0]-a[aa,0];v=a[bb,1]-a[aa,1]
    dist=np.hypot(u,v)
    sep=dist/np.sqrt(a[aa,2]*a[bb,2])
    ratio=a[bb,2]/a[aa,2]
    m=(sep>=2.45)&(sep<=9.5)&(ratio>=.52)&(ratio<=2.15)&(dist<=192)
    if physical:
        m&=(sep>=3.2)&(sep<=7.2)&(ratio>=.8)&(ratio<=1.65)&(a[aa,2]>=9.5)&(a[aa,2]<=22)&(a[bb,2]>=11.5)&(a[bb,2]<=22)
    if not m.any():return []
    aa,bb=aa[m],bb[m];ang=np.arctan2(v[m],u[m])*180/np.pi
    rows=[]
    for kind,ref in [('R',180 if mirror else 0),('D',90)]:
        target=np.rint((ref-ang)*(NA/360)).astype(int)
        inds=(target[:,None]+np.arange(-2,3))%NA
        s=sc[aa[:,None],inds];t=sy[bb[:,None],inds]
        j=s.argmax(1);l=t.argmax(1);pos=np.arange(len(aa))
        sv,tv=s[pos,j],t[pos,l]
        q=.75*np.minimum(sv,tv)+.25*np.maximum(sv,tv)
        for h in np.argsort(-q,kind='stable')[:k]:
            b,c=aa[h],bb[h]
            rows.append((('p' if physical else '')+kind,page,cut,b,c,q[h],sv[h],tv[h],inds[h,j[h]]*360/NA,inds[h,l[h]]*360/NA,ang[h],*a[b,:3],*a[c,:3]))
    return rows
single_head='tag page cut obj score t '+' '.join(names)
pair_head='tag page cut a b score sc sy tc ty angle x y r u v s'
def prune(rows,pair=False,maxeach=80):
    seen=defaultdict(list)
    i,j=(5,11) if pair else (4,6)
    for r in sorted(rows,key=lambda v:-v[i]):
        g=seen[(r[0],r[1])]
        if len(g)>=maxeach:continue
        if any((v[j]-r[j])**2+(v[j+1]-r[j+1])**2<=12**2 and (not pair or (v[j+3]-r[j+3])**2+(v[j+4]-r[j+4])**2<=12**2) for v in g):continue
        g.append(r);yield r
def clean(row):
    return [round(float(t),6) if isinstance(t,(np.floating,float)) else int(t) if isinstance(t,np.integer) else t for t in row]
def analyse(page,proto,reflections=(0,1),cuts=CUTS,k=40,context=False):
    models={m:templates(proto,m) for m in reflections}
    image=field(page)
    tally=[];singles=defaultdict(list);pairs=defaultdict(list)
    for cut in cuts:
        a=objects(image,cut)
        tally.append((page,cut,len(a),sum(adjust('c',a)),sum(adjust('Q',a))))
        if context:
            extra=surrounding(image,a)
            extra[:,I:]=.4*a[:,I:]+.6*extra[:,I:]
        for m,model in models.items():
            scores=getscore(extra if context else a,model)
            singles[m].extend(matches(page,cut,a,scores,proto,k))
            pairs[m].extend(getpairs(page,cut,a,scores,m,k))
    return tally,[(m,*clean(v)) for m,g in singles.items() for v in prune(g,False,k)],[(m,*clean(v)) for m,g in pairs.items() for v in prune(g,True,k)]
def pilot_run(context=False):
    st=time.monotonic();proto=prototype();counts=[];stems=[];combos=[]
    for page in pilot:
        n,s,c=analyse(page,proto,k=150,context=context)
        counts.extend(n);stems.extend(s);combos.extend(c)
        print(page,time.monotonic()-st,len(s),len(c))
        for t,labels in ASSIGN.items():
            if page==187:
                labels=labels+[f'f57v.3.{u+17*j}' for j in range(4) for u in [{'c':16,'Y':17,'Q':14,'x':6,'d':3}[t]]]
            a=np.array([v[3:] for v in s if v[1]==t and v[0]==0],dtype='float64')
            for addr in labels:
                if int(where[addr]['image'])!=page:continue
                u,v,d=relative(a[:,4:],where[addr])
                found=np.flatnonzero(d<=(35 if t=='Q' else 16))
                if len(found):
                    i=found[0];print(t,addr,i+1,'%.3f %.1f angle %.1f'%(a[i,2],d[i],a[i,3]))
                else:print(t,addr,'below',len(a))
        for m in (0,1):
            for t in ('R','D'):
                print('pairs',m,t,[(v[3],round(v[6],3),round(v[12]),round(v[13]),round(v[15]),round(v[16])) for v in c if v[0]==m and v[1]==t][:4])
    tag='pilot_ctx' if context else 'pilot'
    table(tag+'_count','page cut total small large',counts)
    table(tag+'_single','mirror '+single_head,stems)
    table(tag+'_pair','mirror '+pair_head,combos)
if __name__=='__main__':
    pilot_run()
    pilot_run(True)
