"""Independent angular registration on the two comparison panels."""
from marks import *
def robust_circ(im,t,init,center,delta):
    # Iterate a local matched filter across tangential strokes. The
    # hand-selected interval is declared below, not picked by word overlap.
    beta=np.array(init,float)
    off=np.arange(-delta-9,delta+10,dtype=float)
    a=np.linspace(-1,1,25)
    for it in range(3):
        model=beta[0]+beta[1]*np.cos(np.deg2rad(2*t))+beta[2]*np.sin(np.deg2rad(2*t))
        if it>0:
            model+=sh[0]*np.sin(np.deg2rad(t))-sh[1]*np.cos(np.deg2rad(t))
        r=model[None,:,None]+off[:,None,None]
        q=sample(im,*xy(t[None,:,None]+a[None,None,:],r,center))
        z=((np.roll(q,7,0)+np.roll(q,-7,0))/2-q).clip(-12,39).mean(2)
        z=(np.roll(z,1,0)+2*z+np.roll(z,-1,0))*.25
        dim=delta if it==0 else int(delta*.7)
        k=(z-3.5*(off[:,None]/dim)**2)[9:-9].argmax(0)+9
        pk=z[k,np.arange(len(t))]
        vals=model+off[k]
        B=basis(t)
        if it==0:coef=np.array([beta[0],0.,0.,*beta[1:]])
        for wid in (30,24,16,12,10,9,8,7,6):
            w=np.clip((pk-3)/12,.1,1)/(1+((B@coef-vals)/wid)**2)
            coef=np.linalg.lstsq(B*w[:,None],vals*w,rcond=None)[0]
        sh=coef[1:3];beta=coef[[0,3,4]]
    err=vals-B@coef
    x,y=center+sh
    return [beta[0],x,y,*beta[1:],len(t),np.sum(abs(err)<=10),np.median(abs(err))]
def main():
    out=[]
    for label,im,c,init,delta in [('R',194,C1,(1119,8,0),38),('V',195,C2,(1236,31,0),34)]:
        g=photo(im)[:,:,1].astype(float)
        for u,w in [(0,0),(-5,0),(5,0),(0,6),(0,-6)]:
            if im==194:t=np.arange(.5,360,2.)
            else:t=np.mod(np.r_[np.arange(-50,68,2.),np.arange(117,245,2.)],360)
            vals=robust_circ(g,t,init,c+[u,w],delta)
            out.append([label,u,w,*vals])
            print(label,u,w,np.round(vals,2))
    tbl('fits','panel dx dy radius x y cos2 sin2 n close median',out)
def geometries():
    for name in ['R','V','right']:
        centers={'R':C1,'V':C2,'right':np.array([3676,1489])}
        v=[q for q in rr('fits') if q['panel']==name]
        if name=='right':v=rows('circles')[:1]+rows('circles')[2:]
        yield name,'base',centers[name],np.eye(2)
        for i,k in enumerate(v):
            r,x,y,c,d=[float(k[field]) for field in ('radius','x','y','cos2','sin2')]
            for j in ('circle','ellipse'):
                M=np.eye(2) if j=='circle' else np.array([[1+c/r,d/r],[d/r,1-c/r]])
                yield name,j+str(i),np.array([x,y]),M
def wrap(q):return (q+180)%360-180
def pointing():
    methods={name:[(typ,(c,m)) for n,typ,c,m in geometries() if n==name] for name in ['R','V','right']}
    stars=[s for s in rr('large') if s['image']=='195']
    ray=rr('rays')
    edge=[s for s in rr('loci') if s['kind']=='edge']
    trials=[];placements=[];relations=[];assigned=[]
    for meth,geo in methods['V']:
        tt=lambda z,x='x',y='y':degrees(float(z[x]),float(z[y]),geo)[0]
        main=np.array([tt(z) for z in rr('loci') if z['kind']=='ray'])
        outer=np.array([tt(z,'x2','y2') for z in ray])
        side=np.array([tt(z) for z in edge])
        inside=np.array([tt(z,'x1','y1') for z in ray])
        # Each star assigned from coordinates, not by using its identifier.
        for point in ['inner','middle','outer']:
            angle={'middle':main,'inner':inside,'outer':outer}[point]
            ids=[np.argmin((tt(s)-angle)%360)+1 for s in stars]
            ns=[ids.count(k+1) for k in range(17)]
            error=sum(i!=int(s['slot']) for i,s in zip(ids,stars))
            for j,theta in enumerate(side):
                diff=np.abs(wrap(angle-theta))
                order=np.argsort(diff);a,b=order[0:2];t=angle[a]
                placements.append([meth,point,j+1,j+1,theta,a+13,t,wrap(t-theta),diff[b],diff[b]-diff[a]])
            indices=np.array([int(p[5]) for p in placements[-12:]])
            exp=np.r_[np.arange(14,20),np.arange(22,28)]
            trials.append([meth,point,error,' '.join(map(str,ns)),np.count_nonzero(indices!=exp),len(set(indices)),
                           np.median([abs(w[7]) for w in placements[-12:]]),max(abs(w[7]) for w in placements[-12:])])
        for k in range(12):
            if k in (0,6):continue
            u,v=k-1,k
            gaps=wrap(side[v]-side[u])
            relations.append([meth,u+1,v+1,gaps,gaps-20,gaps-22.5,gaps-30])
        for id,star in enumerate(stars):
            p=tt(star);pos=(p-main)%360
            k=pos.argmin();j=(k+1)%17
            gap=(main[j]-p)%360
            assigned.append([meth,id+1,int(star['slot']),k+1,pos[k],gap,star['special']])
    tbl('aligned','geometry point n label theta ray angle delta next margin',placements)
    tbl('association','geometry point misplaced counts wrong_labels unique median maximum',trials)
    tbl('steps','geometry previous following degrees at20 at22 at30',relations)
    tbl('inside','geometry star hand predicted after before green',assigned)
    print('different slots',sum(q[2] for q in trials),'different labels',sum(q[4] for q in trials))
    def t(k,m):
        x,y=float(k['x']),float(k['y'])
        return np.array([degrees(x,y,g)[0] for _,g in methods[m]])
    title=next(z for z in rows('loci') if z['number']=='22')
    word=next(z for z in rr('pointers') if z['locus']=='f67v1.3' and z['group']=='1')
    vz=t(word,'V')
    rz=t(title,'right')
    vals=[]
    for u,(name,_) in enumerate(methods['V']):
        for v,(method,_) in enumerate(methods['right']):
            vals.append([name,method,vz[u],rz[v],wrap(vz[u]-rz[v])])
    print('okal',vz.round(2),rz.round(2))
    tbl('okal','v1 r2 v1_angle r2_angle delta',vals)
if __name__=='__main__':main();pointing()

