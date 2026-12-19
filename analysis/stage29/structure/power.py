"""Conditional simulation on panel vocabularies and observed fragment lengths."""
import study as st
import random, bisect, itertools
import numpy as np
from collections import Counter
def cdf(weights):
    return list(itertools.accumulate(weights))
def gen_setup(rows):
    # Global seam probabilities, weak Dirichlet smoothing on observed outcomes.
    seam,prev,after=Counter(),Counter(),Counter()
    for runs in rows.values():
        for r in runs:
            for x,y in zip(r,r[1:]):
                a,b=st.symbols(x)[-1],st.symbols(y)[0]
                seam[a,b]+=1;prev[a]+=1;after[b]+=1
    z=sum(prev.values())
    sim={}
    for panel,runs in rows.items():
        freq=Counter(itertools.chain.from_iterable(runs))
        words=sorted(freq)
        sym=list(map(st.symbols,words))
        d=st.table(sym)
        base=[freq[t] for t in words]
        start=cdf(base)
        weights={a:[f*(1+seam[a,b[0]]*z/max(after[b[0]],1))/(1+prev[a])
                     for b,f in zip(sym,base)] for a in {w[-1] for w in sym}}
        # More stable base-rate smoothing for uncommon seams.
        weights={a:[.2*f+.8*x for x,f in zip(m,base)] for a,m in weights.items()}
        simple={a:cdf(m) for a,m in weights.items()}
        rich=[cdf([x*(2.5 if y!=2 else 1.) for x,y in zip(weights[w[-1]],d[i].tolist())])
              for i,w in enumerate(sym)]
        donors=[np.nonzero(row&1)[0].tolist() for row in d]
        sim[panel]=(list(map(len,runs)),words,[w[-1] for w in sym],start,simple,rich,donors,weights)
    return sim
def simulation(sim,seed,p,markov):
    random_number=random.Random(seed).random
    def choice(cum):
        return bisect.bisect(cum,random_number()*cum[-1])
    out={}
    hits=opportunities=0
    for panel,(lens,words,tail,start,simple,rich,donors,weights) in sim.items():
        out[panel]=[]
        for n in lens:
            r=[choice(start)]
            for j in range(1,n):
                i=r[-1]
                if j>=2: opportunities+=1
                if j>=2 and random_number()<p and donors[r[-2]]:
                    alts=donors[r[-2]]
                    values=weights[tail[i]]
                    k=alts[choice(cdf([values[a] for a in alts]))]
                    hits+=1
                else:
                    k=choice(rich[i] if markov else simple[tail[i]])
                r.append(k)
            out[panel].append(tuple(words[j] for j in r))
    return out,hits/opportunities
if __name__=='__main__':
    st.evaluate=st.build()
    sim=gen_setup(st.load(st.ZL)[0])
    seed=st.SEED+1000
    draws=199; reps=24
    results=[]
    for effect,markov in [(0,False),(0,True),(.02,True),(.05,True),(.10,True)]:
        trials=[]
        for i in range(reps):
            seed+=2
            x,executed=simulation(sim,seed,effect,markov)
            a=st.summarize(st.run(x,draws,seed+1))
            M=a['M']; S=a['S']
            m=M['overall'];s=S['overall']
            passed=(m['p']<=.01 and s['p']<=.05 and M['positive']*3>=M['eligible']*2 and M['small']['delta']>0)
            trials.append(dict(seed=seed,actual=executed,obs=m['rate'],M=m['delta'],S=s['delta'],
                               M_p=m['p'],S_p=s['p'],passed=passed))
        res=dict(attempt=effect,rich=markov,median={k:float(np.median([t[k] for t in trials]))
                                                   for k in ['actual','obs','M','S']},
                 reject_M=sum(t['M_p']<=.01 for t in trials),reject_S=sum(t['S_p']<=.05 for t in trials),
                 passed=sum(t['passed'] for t in trials))
        print(res,flush=True)
        results.append(dict(**res,trials=trials))
        st.save('power.json',dict(replicas=reps,draws=draws,simulation=results))
