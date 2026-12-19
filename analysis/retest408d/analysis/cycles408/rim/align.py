"""Circular registration of print and manuscript. Never infer glyph names here."""
from printing import *
import itertools
def optimal(v):
    # Least squares on a circle for already clustered differences.
    s=signed(np.asarray(v)-v[0])
    assert np.ptp(s)<175.
    return (s.mean()+v[0])%360
def rank(v):
    return np.argsort(np.argsort(np.array(v))).astype(float)
def quality(a,b):
    d=signed(a-b)
    t=optimal(d)
    delta=signed(d-t)
    return t,np.sqrt(np.mean(delta**2)),np.abs(delta).mean(),max(abs(delta)),delta
def make():
    cases=[];book=[]
    for yr in BKS:
        _,_,signs,planets=pairs(yr)
        series=Counter(q[7] for q in planets)
        word=''.join('1' if i+1 in series else '0' for i in range(12))
        seen=observations()[0]
        for k,d in itertools.product(range(12),(1,-1)):
            arrangement=orient(word,k,d)
            hits=sum(a==b for a,b in zip(seen,arrangement))
            scope=[(k+d*i)%12 for i in range(12)]
            data=[i for i in range(12) if seen[i]=='1' and arrangement[i]=='1']
            record=[yr,k+1,d,word,arrangement,len(data),hits,12-hits]
            cases.append(record)
            if hits==12 and yr==1500:
                for i,s in enumerate(scope):
                    _,place,n,name,a,b,t,contrast,ruler=signs[s]
                    planet=next((q for q in planets if q[7]==place),None)
                    if planet:assert planet[1]==ruler
                    book.append([yr,i+1,place,n,name,a,b,t,ruler,heads[i],planet[1] if planet else '-',
                                 planet[5] if planet else '',planet[6] if planet else ''])
    table('placement','year start direction source rotated matched agreements mismatches',cases)
    table('orientation','year id ordinal number sign begin end middle ruler inscription mark planet_theta planet_r',book)
    print([r for r in cases if not r[-1]])
    assert len(book)==12
    return book
def probes():
    return {
        'disk':{int(z['id']):(float(z['angle']),float(z['radius'])) for z in rows('faces')},
        **{c:{int(z['view']):(float(z['theta']),float(z['r'])) for z in rows('loci') if z['class']==c} for c in ('between','red','face')}}
def alignment():
    q=make()
    ideal={z[1]:(z[2]-.5)*30 for z in q}
    mid={z[1]:z[7] for z in q}
    sp={z[1]:z[11] for z in q if z[9]}
    spec={z[1]:z[12] for z in q if z[9]}
    result=[];by=[];compare=[]
    for label,data in probes().items():
        for sel in ('all','seven'):
            if label=='between' and sel=='all':continue
            idx=sorted(set(data)&(set(sp) if sel=='seven' else set(data)))
            targets={k:v for k,v in [('ideal',ideal),('division',mid),('planet',sp)] if sel=='seven' or k!='planet'}
            a=np.array([data[i][0] for i in idx])
            r=np.array([data[i][1] for i in idx])
            for basis,src in targets.items():
                b=np.array([src[i] for i in idx])
                rotation,rmse,absmean,extreme,delta=quality(a,b)
                d160=abs(signed(a-b-160))
                for i,u,v,d in zip(idx,a,b,delta):by.append([label,sel,basis,i,u,v,d,signed(u-v-160)])
                result.append([label,sel,basis,rotation,rmse,absmean,extreme,np.sqrt(np.mean(d160**2)),max(d160),np.ptp(r)])
            if sel=='seven':
                # Test whether actual angular displacements from the cell
                # centres help. Preserve the cell assignment and permute
                # only the seven fine offsets. No refitting the angles.
                t=np.array([mid[i] for i in idx]);b=np.array([sp[i] for i in idx])
                d=signed(b-t)
                j=np.array(list(itertools.permutations(range(7))))
                c=signed(a-t-optimal(signed(a-t)))
                err=np.mean((c[None,:]-d[j]+d.mean())**2,1)**.5
                wr=rank(r)-3;sr=rank([spec[i] for i in idx])-3
                corr=(sr[j]*wr).sum(1)/28
                compare.append([label,np.sqrt(np.mean(c**2)),err[0],np.mean(err),np.sum(err<=err[0]+1.e-9),len(err),corr[0],np.sum(corr>=corr[0]-1.e-9)])
    table('registration','object sample basis rotation rmse mad extreme rmse160 max160 radial_span',result)
    table('angles','object sample basis id ms print residual residual160',by)
    table('shifts','object rmse_middle rmse_actual rmse_random rank n rho ge',compare)
    for r in result:
        if r[0]=='disk' or r[0]=='between':print(*r[:3],np.round(r[3:],2))
    return result
def tolerance():
    out=[]
    for yr in BKS:
        m,e,s,p=pairs(yr)
        for k,g in [('primary',m),('isotropic',(m[0],np.eye(2))),('raw',(np.array(P0[yr][:2]),np.eye(2)))]:
            for v in p:
                _,code,word,x,y,_,_,ix,*_=v
                row=s[ix-1];a,b=row[4],row[5]
                x0,y0=polar(a,290,m);x1,y1=polar(b,290,m)
                a=degrees(x0,y0,g)[0];b=degrees(x1,y1,g)[0]
                for disp in (3,6,10):
                    vals=[]
                    # centre perturbed by 1 px/cardinal, mark by disp.
                    for i,j in itertools.product([-1,1],repeat=2):
                        d=(g[0]+np.array([i,j]),g[1])
                        t0=degrees(x0,y0,d)[0];t1=degrees(x1,y1,d)[0]
                        for u,w in itertools.product((-disp,disp),repeat=2):
                            theta=degrees(x+u,y+w,d)[0]
                            vals.append(min(signed(theta-t0),signed(t1-theta)))
                    out.append([yr,k,code,disp,min(vals),max(vals),sum(f>0 for f in vals),len(vals)])
    table('tolerance','year geometry planet jitter min_margin max_margin same settings',out)
if __name__=='__main__':alignment();tolerance()
