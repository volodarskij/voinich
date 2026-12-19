from biparts import *
from ambiguity import ABC
from itertools import product
DECK={'alpha':28,'beta1':14,'beta2':11,'beta3':11,'gamma1':7,'gamma2':7}
WEIGHTS=[key for key,v in DECK.items() for _ in range(v)]
CODES=cells()
PAIRS=list(product(ABC,repeat=2))
def make(pool,kind,rng):
    seq=[]
    for p in SIG:
        source=[w for a,w in pool.items() if pg(a)==p];n=len(source)
        if kind in ('independent','letters'):
            raw=[z for w in source if (z:=parts(w))]
            starter=[r[0] for r in raw];end=[r[1] for r in raw];rng.shuffle(end)
            if kind=='letters':
                # Independent sampling at each glyph position, no hidden pairs.
                choices=list(zip(*(x+y for x,y,z in raw)))
                starter=[''.join(rng.choice(q) for q in choices[:2]) for r in raw]
                end=[''.join(rng.choice(q) for q in choices[2:]) for r in raw]
            seq.extend((p,a,b,r[2]) for a,b,r in zip(starter,end,raw))
        else:
            distinct=n if kind=='different' else (n+3)//4 if kind=='repeat4' else round(n*2/3)
            msg=rng.sample(PAIRS,distinct)
            words=(msg*4)[:n];assert len(words)==n
            random_word=lambda a,b:CODES['prefix'][rng.choice(WEIGHTS),a]+CODES['suffix'][rng.choice(WEIGHTS),b]
            if kind=='copy':
                same={k:random_word(*k) for k in msg}
                encoded=[same[k] for k in words]
            else:encoded=[random_word(*k) for k in words]
            seq.extend((p,*v) for w in encoded if (v:=parts(w)))
    return seq
def main():
    seeds=np.random.default_rng(167108).integers(1,2**62,size=(2,6,120))
    test=[];sums=[];G=groups()
    for kk,src in enumerate(('agree','paper')):
        for ii,kind in enumerate(('different','repeat','repeat4','copy','independent','letters')):
            scores=defaultdict(list)
            for i,seed in enumerate(seeds[kk,ii]):
                sample=make(G[src],kind,random.Random(int(seed)))
                rng=np.random.default_rng(int(seed)+1)
                for mode in ('between','local','length'):
                    obs,shuf=compare(sample,rng,499,mode=mode,batch=499)
                    for j,metric in [(0,'both'),(3,'one')]:
                        a=obs[j];sim=shuf[:,j]
                        p=(int((sim>=a).sum())+1)/500
                        test.append((src,kind,i,int(seed),len(sample),mode,metric,a,sim.mean(),p))
                        scores[mode,metric].append([len(sample),a,sim.mean(),p<=.05,p<=.0125])
            for (mode,metric),data in scores.items():
                m=np.array(data);sums.append((src,kind,mode,metric,len(m),*m.mean(axis=0)[:3],*m.sum(axis=0)[3:]))
            print(src,kind,[int(sum(x[3] for x in scores[k])) for k in [('between','one'),('local','both'),('length','both')]],flush=True)
    table('simulated.tsv','set kind draw seed n null feature observed expected tail',test)
    table('power.tsv','set kind null feature trials n observed expected below05 below0125',sums)
if __name__=='__main__':main()
