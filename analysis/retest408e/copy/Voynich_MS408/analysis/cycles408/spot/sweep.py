from window import *
from concurrent.futures import ProcessPoolExecutor
OPTIONS={'narrow':dict(step=4,radius=30),'large':dict(radius=34),'base':dict()}
LIMIT={'narrow':.796509,'large':.763119,'base':.753278}
def init():
    global bank
    bank={lab:Detector(**a) for lab,a in OPTIONS.items()}
def run(pg):
    im=field(pg)
    vals=[];meas=[];gr=[]
    for tag,d in bank.items():
        limit=LIMIT[tag]
        peaks=d.scan(im)
        a=[np.ascontiguousarray(peaks[peaks[:,5]==i,:5]) for i in range(4)]
        for j in (0,1):
            pairs=combine(im.shape,j,a[2*j],a[2*j+1],.53)
            # upper bound on the number of distinct hits above threshold
            k=max(40,np.count_nonzero(pairs[:,0]>=limit-.00001))
            best=unique(pairs,top=k)
            record=[r for i,r in enumerate(best) if i<40 or round(float(r[0]),6)>=limit]
            vals.extend([tag,pg,j,i,*r] for i,r in enumerate(record,1))
            meas.append([tag,pg,j,len(a[2*j]),len(a[2*j+1]),len(pairs),len(record),sum(round(float(r[0]),6)>=limit for r in record),0 if not record else record[0][0]])
    return vals,meas
def main():
    start=time.monotonic();vals=[];meas=[]
    # Page ids are shorthand for the suffixes of the Yale image identifiers.
    ids=sorted(set(images)-{187,192})
    assert len(ids)==202
    with ProcessPoolExecutor(max_workers=4,initializer=init) as p:
        for i,(v,m) in enumerate(p.map(run,ids,chunksize=1),1):
            vals.extend(v);meas.extend(m)
            if i%10==0 or i==len(ids):
                print(i,'photos in',round(time.monotonic()-start,1),'seconds',len(vals),'matches',flush=True)
    table('matches','mode page mirror rank '+PCOLS,vals)
    table('sweep','mode page mirror c Y pairs kept ge best',meas)
    z=[]
    for tag in LIMIT:
        for j in (0,1):
            close=[r for r in meas if r[0]==tag and r[2]==j]
            key=max(close,key=lambda r:r[-1])
            z.append([tag,j,LIMIT[tag],len(close),sum(r[6] for r in close),sum(r[7] for r in close),sum(r[7]>0 for r in close),key[-1],key[1]])
            print(z[-1])
    table('limits','mode mirror limit photos kept ge pages top page',z)
if __name__=='__main__':main()
