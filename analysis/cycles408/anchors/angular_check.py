"""Control maximum over shifts in a permutation; position agreement from photos."""
from angular import *
from scale import samples
def controls(sim,number,rng):
    # Simultaneously score every offset from 1 to n//2.
    n=len(sim)
    i=np.arange(n);lags=np.arange(1,n//2+1)
    nxt=(i+lags[:,None])%n
    vals=sim[i,nxt].mean(1)
    maximum=vals.max()
    refs=[]
    for lo in range(0,number,50):
        perm=rng.uniform(size=(min(number-lo,50),n)).argsort(axis=1)
        tmp=sim[perm[:,None,:],perm[:,nxt]].mean(2)
        refs.extend(tmp.max(1))
    refs=np.array(refs)
    return [n,int(vals.argmax()+1),maximum,np.mean(refs),np.quantile(refs,.95),np.max(refs),int(sum(refs>=maximum-1e-10)),number]
def agree(sim):
    # Infer which of the other 17 marks in each row is visually closest.
    out=[]
    for i in range(len(sim)):
        for q in range(4):
            if q==i//17:continue
            score=sim[i,q*17:q*17+17];k=int(np.argmax(score));a=i%17
            out.append((i+1,1+a,q+1,k+1,score[k],score[a],int(k==a),1+int(sum(score>score[a]))))
    return out
def run():
    rng=np.random.default_rng(1281957)
    v=contrast(photos('f57')[0]);x=ring_field(v)
    out=[];ranked=[];best=[]
    for floor,n,w in itertools.product((12,15,18,21,24),(2,4),(4,8,12,16,20,24)):
        y=x>floor
        q=segment(y,n,w);a=descriptor(y,q);sim,s=measure(a)
        key=(floor,n,w)
        trials=9999 if key==(18,4,12) else 999
        out.append(['projected',*key,*controls(sim,trials,rng)])
    src,l,r=next(samples())
    q=[(int(np.floor(a*16)),int(np.ceil(b*16))) for a,b in zip(l,r)]
    for floor in (12,15,18,21,24):
        y=x>floor
        sim,s=measure(descriptor(y,q))
        out.append(['photo',floor,0,0,*controls(sim,9999,rng)])
        ranked.extend([(floor,i+1,z) for i,z in enumerate(s)])
        best.extend((floor,*r) for r in agree(sim))
        print(out[-1],sum(t[-2] for t in best if t[0]==floor),'of 204')
    table('angular_control','mode floor minimum gap n lag maximum control_mean control95 control_max ge trials',out)
    table('photo_period','floor lag similarity',ranked)
    table('photo_match','floor index column row nearest best actual hit rank',best)
if __name__=='__main__':run()
