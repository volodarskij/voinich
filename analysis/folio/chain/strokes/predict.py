from extended import *

def ids(a):
    d={}
    return np.array([d.setdefault(v,len(d)) for v in a],int)

def evaluate(data,tag,trials):
    q=ids(r['q'] for r in data)
    shape=np.array([[int(r['joined']),int(r['label'])-1,int(r['loop'])] for r in data])
    gi={(r['page'],str(r['gi'])):i for i,r in enumerate(data)}
    g=ids((r['page'],r['opening'],r['initial']) for r in data)
    order=np.argsort(g)
    tasks=[]
    for target in ['sign','head','next_word','C','K','next_gi']:
        ix=np.array([i for i,r in enumerate(data) if (r['page'],str(r[target])) in gi] if target=='next_gi' else [i for i,r in enumerate(data) if r[target]!=''])
        a=[data[i] for i in ix]
        y=ids(r[target] for r in a) if target!='next_gi' else np.array([gi[r['page'],str(r[target])] for r in a])
        base=ids((r['lang'],r['opening'],r['initial']) for r in a)
        detail=ids((r['lang'],r['prefix'] if target in ('sign','C','K','next_gi') else r['word']) for r in a)
        tasks.append((target,ix,y,base,detail))
    def score(sh,first):
        results=[]
        for name,ix,y0,base,detail in tasks:
            f=q[ix];nf=q.max()+1
            y=y0 if name!='next_gi' else sh[y0,0]
            levels=int(y.max())+1
            def outside(v):
                if v.max()>10000:v=np.unique(v,return_inverse=True)[1]
                return np.bincount(v)[v]-np.bincount(v*nf+f)[v*nf+f]
            def prob(v,prior,k):
                return (outside(v*levels+y)+k*prior)/(outside(v)+k)
            # Fixed escape distribution on the alphabet of possible EVA strings.
            if name=='next_word':
                prior=np.array([.2*.8**(len(data[i][name])-1)*19.**(-len(data[i][name])) for i in ix])
            else:prior=1/(26 if name=='sign' else 25 if name=='head' else 2)
            p0=(outside(y)+5*prior)/(outside(np.zeros(len(ix),int))+5)
            p=prob(base,p0,30)
            ref=prob(detail,p,10)
            for k,mode in enumerate(('joined','four','loop')):
                z=sh[ix,k]
                # Apply a variant-specific model with fixed 25% weight.
                alt=prob(detail*3+z,prob(base*3+z,p0,30),10)
                pred=.75*ref+.25*alt
                gain=np.log2(pred/ref)
                results.append(gain.mean())
                if first:
                    folds=[]
                    for fold in sorted(set(f)):
                        ii=f==fold
                        folds.append(gain[ii].mean())
                        byfold.append(dict(subset=tag,target=name,feature=mode,quire=data[ix[np.flatnonzero(ii)[0]]]['q'],N=int(ii.sum()),gain=folds[-1]))
                    rows.append(dict(subset=tag,target=name,feature=mode,N=len(ix),base=-np.log2(ref).mean(),
                                     extended=-np.log2(pred).mean(),gain=gain.mean(),wins=sum(x>1e-10 for x in folds),folds=len(folds)))
        return results
    rng=np.random.default_rng(42)
    rows=[];byfold=[]
    values=[score(shape,True)]
    for _ in range(trials):
        fake=shape.copy()
        fake[order]=shape[np.argsort(g+rng.random(len(g)))]
        values.append(score(fake,False))
    v=np.array(values)
    z=np.abs(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for j,r in enumerate(rows):
        r.update(null=v[1:,j].mean(),adjusted=np.mean(z.max(1)>=z[0,j]))
    return rows,byfold

if __name__=='__main__':
    data=load(D/'extended-samples.tsv')
    rr=[];ff=[]
    for tag,a in [('all',data),('agree',[r for r in data if r['agree']=='1'])]:
        s,f=evaluate(a,tag,999)
        rr.extend(s);ff.extend(f)
    write(D/'cv-prediction.tsv',rr)
    write(D/'cv-prediction-folds.tsv',ff)
