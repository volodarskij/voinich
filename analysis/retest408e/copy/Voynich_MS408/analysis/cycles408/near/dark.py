"""Contrast in unaltered source, area and a permutation diagnostic."""
from points import *
from collections import Counter
from sky import orient
from band import divide
def features():
    x,y=np.array([(float(z['x']),float(z['y'])) for z in rr('little')]).T
    who=np.array([int(z['wedge']) for z in rr('little')])
    img=photo()[:2840,:2340].astype(float)
    obs=[];params=[];discs=[]
    d=np.arange(-27,28.)
    q,r=np.meshgrid(d,d);a=np.hypot(q,r)
    ins=np.stack([sample(img[:,:,i],x[:,None,None]+q,y[:,None,None]+r) for i in (0,1,2)],1)
    for rad in (8,10,12):
        base=np.median(ins[:,:,(a>rad+4)&(a<rad+11)],2)
        clr=np.percentile(ins[:,:,a<=rad],15,axis=2)
        contrast=base-clr
        if rad==10:
            for i,s in enumerate(who):
                obs.append([i+1,s,*base[i],*clr[i],*contrast[i]])
        for i in range(3):
            v=contrast[:,i]
            mid=np.array([np.median(v[who==j]) for j in range(1,13)])
            avg=np.array([np.mean(v[who==j]) for j in range(1,13)])
            pos=np.array([np.percentile(v[who==j],85) for j in range(1,13)])
            for tag,m in [('median',mid),('mean',avg),('dark',pos)]:
                approach,cut=divide(m,'variance')
                k=approach.count('1')
                top=''.join(str(int(j in np.argsort(-m)[:6])) for j in range(12))
                mask=''.join(z['red'] for z in rows('faces'))
                phases=[(i,d) for i,d in itertools.product(range(12),(-1,1))]
                dist=[sum(a!=b for a,b in zip(orient(mask,i,d),top)) for i,d in phases]
                params.append([rad,i,tag,approach,k,cut,top,min(dist),sum(v==0 for v in dist)])
                if rad==10 and i==1 and tag=='median':
                    for j in range(12):
                        discs.append([j+1,mid[j],avg[j],pos[j],int(approach[j]),int(top[j]),int(mask[j])])
                    print(np.round(mid,1),approach,round(cut),top,min(dist))
    tbl('intensity','id wedge R0 G0 B0 R1 G1 B1 red green blue',obs)
    tbl('palette','radius channel statistic natural n cut top mismatch exact',params)
    tbl('row_colour','id median mean p85 natural top f67r2',discs)
def corr(u,v):
    a=u-u.mean();b=v-v.mean()
    return np.dot(a,b)/math.sqrt(np.dot(a,a)*np.dot(b,b))
def run():
    w=rr('wedges')
    count=np.array([int(q['count']) for q in w],float)
    area=np.array([float(q['area']) for q in w])
    print('counts',sum(count),'triangular area',round(corr(area,count),3))
    measures={'area':area}
    for ed in ('ZL','IT'):
        for kind in ('EVA','joined','groups'):
            t=[flat(data(ed)[q['locus']][2]) for q in w]
            if kind=='groups':t=[q[ed].replace(',','.').split('.') for q in w]
            elif kind=='joined':t=[units(z,True) for z in t]
            measures[ed+kind]=np.array(list(map(len,t)),float)
    extra=rr('row_colour')
    measures['contrast']=np.array([float(q['median']) for q in extra])
    measures['large']=np.array([1,1,1,2,2,2,2,2,2,2,2,2],float)
    stats=[];diffs=[]
    g=np.random.default_rng(671114)
    inc=np.arange(12)
    pp=np.argsort(g.random((49999,12)),axis=1)
    for key,z in measures.items():
        norm=((z-z.mean())/np.linalg.norm(z-z.mean()))
        for alt,v in [('full',count),('one_more',count+(inc==4)),('omit',count-(inc==4))]:
            cs=(v-v.mean())/np.linalg.norm(v-v.mean())
            perms=np.array([(i+inc*d)%12 for i in range(12) for d in (1,-1)])
            res=(cs[perms]*norm[None,:]).sum(1)
            more=((cs[pp]*norm[None,:]).sum(1)>=res[0]-1e-10).sum()
            r2=np.linalg.lstsq(np.stack([np.ones(12),z],1),v,rcond=None)[0]
            negative=0
            pred=v.mean()+0.*v
            for i in range(12):
                sel=inc!=i
                t=np.linalg.lstsq(np.stack([np.ones(11),z[sel]],1),v[sel],rcond=None)[0]
                pred[i]=t[0]+t[1]*z[i]
            stats.append([key,alt,res[0],np.sum(res>=res[0]-1e-10),len(res),more+1,len(pp)+1,
                          np.mean(abs(v-pred)),sum(np.rint(pred)==v),max(res),int(np.argmax(res)),*r2])
            if alt=='full':
                for j in inc:diffs.append([key,j+1,z[j],v[j],v[j]-z[j],pred[j]])
                print(key,round(res[0],3),round((more+1)/(len(pp)+1),4),'correct',sum(np.rint(pred)==v))
    tbl('associated','feature count r ge_rotations rotations ge_permutations permutations mae rounded best best_index intercept slope',stats)
    tbl('predict','feature id value stars delta estimate',diffs)
if __name__=='__main__':features();run()

