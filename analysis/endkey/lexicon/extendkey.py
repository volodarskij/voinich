"""Exact top-50 bound via assignment of the remaining five used units."""
from narrow import *
from itertools import product
from functools import lru_cache

MORE=('ch','l','sh','in','ckh')
def setup():
    group=ek.top(original())
    buckets=defaultdict(list)
    for w in group:
        symbols=tuple(t for t in MORE if t in w)
        assert set(w)<=set(TYPES+list(MORE))
        buckets[symbols].append(w)
    assert set(buckets)=={(),('ch',),('l',),('sh',),('in',),('ch','l'),('ch','ckh')}
    return group,buckets

def optimize(k,bank,group,buckets):
    free=sorted(set(ek.alpha)-set(k.values()))
    def weights(symbols,values):
        key={**k,**dict(zip(symbols,values))}
        valid=[w for w in buckets[symbols] if ek.decode(w,key) in bank]
        return len(valid),sum(group[w] for w in valid)
    fixed=weights((),())
    singles={a:[weights((a,),(v,)) for v in free] for a in MORE[:-1]}
    best=[(-1,-1,()),(-1,-1,())]
    for b,x in enumerate(free):
        rows=[]
        for a in MORE[1:]:
            scores=[]
            for j,u in enumerate(free):
                if j==b:continue
                q=s=0
                if a!='ckh':q,s=singles[a][j]
                if a in ('l','ckh'):
                    m,n=weights(('ch',a),(x,u))
                    q+=m;s+=n
                scores.append((q,s,j))
            rows.append(scores)
        for target in range(2):
            # For each of 4 variables retaining its top 4 is sufficient:
            # the other three can occupy at most 3 of those entries.
            vals=[sorted([(v[target],v[1-target],v[2]) for v in row],reverse=True)[:4] for row in rows]
            a0=fixed[target]+singles['ch'][b][target]
            b0=fixed[1-target]+singles['ch'][b][1-target]
            if (a0+sum(r[0][0] for r in vals),b0+sum(r[0][1] for r in vals))<=best[target][:2]:continue
            for u,v,t in product(*vals[:3]):
                inds={u[2],v[2],t[2]}
                if len(inds)<3:continue
                h=next(z for z in vals[-1] if z[2] not in inds)
                primary=a0+u[0]+v[0]+t[0]+h[0]
                second=b0+u[1]+v[1]+t[1]+h[1]
                if (primary,second)>best[target][:2]:
                    best[target]=(primary,second,(b,u[2],v[2],t[2],h[2]))
    for target,(m,n,ix) in enumerate(best):
        values=[free[j] for j in ix]
        full={**k,**dict(zip(MORE,values))}
        assert len(set(full.values()))==16
        good=[w for w in group if ek.decode(w,full) in bank]
        score=(len(good),sum(group[w] for w in good))
        assert (m,n)==(score[target],score[1-target])
        yield [*score,*values,','.join(ek.name(w) for w in group if w not in good)]
def main():
    c=latin();freq,med,_=collect()
    labels={'union':set(c)|set(freq),'medieval':{w for w,n in med.items() if n}}
    keys=choices()
    group,buckets=setup()
    print('top 50 tokens',sum(group.values()))
    out=[]
    for label,bank in labels.items():
        by=defaultdict(list)
        for i,k in keys:
            if not all(ek.decode(w,k) in bank for w in SEEDS[:6]):continue
            seven=ek.decode(SEEDS[-1],k) in bank
            for name,v in zip(('types','tokens'),optimize(k,bank,group,buckets)):
                out.append([label,i,int(seven),name,*v])
                by[6,name].append((v[0:2] if name=='types' else v[0:2][::-1],i))
                if seven:by[7,name].append((v[0:2] if name=='types' else v[0:2][::-1],i))
        for test,cases in by.items():
            print(label,test,len(cases),'best',max(cases),flush=True)
    write('extension.tsv','bank id seven objective types tokens '+' '.join(MORE)+' gaps',out)
if __name__=='__main__':main()
