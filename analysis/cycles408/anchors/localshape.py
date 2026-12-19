"""Direct local comparison from one circle to the next."""
from angular import *
from frames import vals
def prep():
    entries={t[0]:t for t in vals()}
    raw=[]
    with (H/'boxes57.tsv').open() as f:
        for i,z in enumerate(csv.DictReader(f,delimiter='\t'),1):
            name='f57v.3.'+str(i)
            if name in entries:
                raw.append(entries[name])
            else:
                x,y=polar(float(z['mid']),921)
                a=float(z['clockwise'])
                # Angular width in Yale photosites + a common radial span.
                w=float(z['deg_span'])*np.pi/180*921
                raw.append([name,z['code'],x,y,(w+64)/2,a,0,0])
    raw.extend([z for z in entries.values() if not z[0].startswith('f57v.3.')])
    return raw
def locations(r,variants):
    x,y,w,a=r[2:6]
    c=np.deg2rad(a);cs=np.cos(c);sn=np.sin(c)
    dx,dy,k,da=variants.T
    z=np.deg2rad(a+da)
    yy,xx=np.meshgrid(np.linspace(-.68,.68,32),np.linspace(-.68,.68,32),indexing='ij')
    xx=xx[None,:]*k[:,None,None]*w
    yy=yy[None,:]*k[:,None,None]*w
    u=x+(dx*cs+dy*sn)*w
    v=y+(dy*cs-dx*sn)*w
    return (u[:,None,None]+np.cos(z[:,None,None])*xx+np.sin(z[:,None,None])*yy,
            v[:,None,None]-np.sin(z[:,None,None])*xx+np.cos(z[:,None,None])*yy)
def view(v,r,variants):
    q=sample(v,*locations(r,variants))
    return q
def unit(y):
    g=1/(1+(np.hypot(*np.mgrid[-15.5:16,-15.5:16])/14)**10)
    norm=np.clip((y-4)/np.maximum(12,np.quantile(y,.96,axis=(1,2)))[:,None,None],0,1)
    f=(g*norm).reshape(len(y),-1)
    return f/np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-8)
def run():
    data=prep()
    v=contrast(photos('f57')[0])
    zero=np.array([[0,0,1,0]])
    tests=np.vstack([unit(view(v,r,zero)) for r in data[:68]])
    mix=np.array(list(itertools.product([0,-.08,.08,-.16,.16],[0,-.08,.08,-.16,.16],[1,.85,1.15],[0,-9,9])))
    output=[];ranked=[];km=[]
    scores=[]
    for r in data[68:]:
        rr=unit(view(v,r,mix))
        sim=tests@rr.T
        best=sim.max(1);scores.append(best)
        order=np.argsort(-best)
        for rank,i in enumerate(order,1):
            d=data[i];k=int(sim[i].argmax())
            output.append([r[0],r[1],rank,i+1,i%17+1,d[1],best[i],sim[i,0],*mix[k]])
        med=np.median(best.reshape(4,17),axis=0)
        for rank,j in enumerate(np.argsort(-med),1):
            ranked.append([r[0],r[1],rank,j+1,med[j]])
    ar=np.array(scores)
    for i,r in enumerate(data[:68]):
        if i%17 in (6,7):
            km.append([r[0],r[1],*ar[:4,i],'m' if ar[0,i]>ar[1,i] else 'k','m' if ar[0,i]>max(ar[1:4,i]) else 'k'])
    table('local_km','name ZL m55 k514 k251 k417 inner all',km)
    table('match57','ref code rank index column ZL similarity unmoved dx dy factor angle',output)
    table('median57','ref code rank column median',ranked)
if __name__=='__main__':run()
