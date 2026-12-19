"""Minimum size of two unrestricted dictionaries and maximum coverage at fixed lengths.
One 0/1 column per available left/right factor and per way to cut a distinct form.
At most one cut is selected for each type. Occurrences always use the same cut.
"""
from corpus import *
import time,math
from itertools import product
def caps(grouped=True):
    return [Counter(len(units(w,grouped)) for w in cells()[name].values()) for name in ('prefix','suffix')]

def problem(freq,profile=None,limit=120,unique=False):
    import highspy as hi
    model=hi.Highs()
    for k,v in dict(output_flag=False,threads=1,time_limit=float(limit),random_seed=408,mip_rel_gap=0.0).items():model.setOptionValue(k,v)
    # Sorted inputs keep the proof reproducible with the same solver version.
    types=sorted(freq)
    candidates={w:[(w[:i],w[i:]) for i in range(1,len(w)) if not profile or all(profile[j][len(q)] for j,q in enumerate([w[:i],w[i:]]))] for w in types}
    valid=[w for w in types if candidates[w]]
    available=[Counter(pair[j] for w in valid for pair in candidates[w]) for j in (0,1)]
    if not profile and not unique:
        # Keep one private/private option only if no other options are available.
        # It costs one unused cell in each bank and can always be replaced.
        for w in valid:
            cand=[(x,y) for x,y in candidates[w] if available[0][x]>1 or available[1][y]>1]
            candidates[w]=cand or candidates[w][:1]
    bank=[{s:model.addBinary() for s in sorted({p[j] for w in valid for p in candidates[w]})} for j in (0,1)]
    if unique:
        from residual import guard
        guard(model,bank)
    allcuts={}
    using=defaultdict(list)
    for w in valid:
        bits=[]
        for a,b in candidates[w]:
            z=allcuts[w,a,b]=model.addBinary()
            for j,s in enumerate([a,b]):
                using[j,s].append(z);model.addConstr(z<=bank[j][s])
            bits.append(z)
        if profile:model.addConstr(model.qsum(bits)<=1)
        else:model.addConstr(model.qsum(bits)==1)
    for j in (0,1):
        for s,col in bank[j].items():model.addConstr(col<=model.qsum(using[j,s]))
    if profile:
        for j in (0,1):
            for L,n in sorted(profile[j].items()):
                model.addConstr(model.qsum(col for s,col in bank[j].items() if len(s)==L)<=n)
        model.maximize(model.qsum(freq[w]*z for (w,a,b),z in allcuts.items()))
    else:
        peak=model.addIntegral(lb=0,ub=len(valid))
        for m in bank:model.addConstr(model.qsum(m.values())<=peak)
        model.minimize(peak)
    info=model.getInfo()
    assert model.getModelStatus() in [hi.HighsModelStatus.kOptimal,hi.HighsModelStatus.kTimeLimit],model.getModelStatus()
    assert model.getSolution().value_valid
    value=round(model.getObjectiveValue());bound=info.mip_dual_bound
    solution={w:(a,b) for (w,a,b),z in allcuts.items() if model.val(z)>.5}
    chosen=[{pair[j] for pair in solution.values()} for j in (0,1)]
    assert sum(model.val(z)>.5 for z in allcuts.values())==len(solution)
    if profile:
        assert sum(freq[w] for w in solution)==value
        bound=math.floor(bound+1e-6)
        for j,c in enumerate(chosen):assert Counter(map(len,c))<=profile[j]
    else:
        assert set(solution)==set(valid)
        assert max(map(len,chosen))==value
        bound=math.ceil(bound-1e-6)
    return (len(types),sum(freq.values()),len(valid),len(solution),sum(freq[w] for w in solution),*(len(c) for c in chosen),value,bound,int(bound==value)),solution

def mixed():
    rng=__import__('random').Random(420010)
    allcells=cells()
    pos={}
    for i in range(299):
        a,b=[rng.choice(list(allcells[s].values())) for s in ('prefix','suffix')]
        pos['positive.'+str(i+1)]=a+b
    yield 'positive',pos
    for ed in ['ZL','IT']:
        wordlist=[]
        for a,(t,raw,s) in data(ed).items():
            if pg(a) not in SIG and t.startswith('P'):
                wordlist.extend(w for w in re.split('[.,]',s) if w and '?' not in w)
        grouped=[glyphs(w) for w in wordlist]
        # Draw left-to-right from local bigram frequencies conditional on position and length.
        nodes=defaultdict(list)
        for u in grouped:
            for i,c in enumerate(u):
                nodes[len(u),i,u[i-1:i] if i else ''].append(c)
        obs=groups()[ed];tok=sorted(set(obs.values()))
        fake={}
        for w in tok:
            ln=len(glyphs(w));word=''
            for j in range(ln):
                v=nodes[ln,j,word[-1:]]
                if v:word+=rng.choice(v)
                else:word+=rng.choice('adehilorty')
            fake[w]=eva(word)
        yield 'noise'+ed,{p:fake[w] for p,w in obs.items()}
def run():
    pools=groups()|dict(mixed())
    summary=[];result=[]
    for src in ['agree','one','ZL','IT','paper','paperIT','positive','noiseZL','noiseIT']:
        for grouped in ([True,False] if src in ('agree','ZL','IT') else [True]):
            for cond in ('free','profile'):
                # The synthetic positive consists of raw, unmodified code strings.
                # At a boundary a "c" and "h" may fuse in a joined transliteration.
                use=grouped if not src=='positive' else False
                freq=Counter(units(w,use) for w in pools[src].values())
                start=time.monotonic()
                scores,z=problem(freq,caps(use) if cond=='profile' else None)
                tag=(src,'glyphs' if use else 'letters',cond)
                print(*tag,*scores,round(time.monotonic()-start,2),flush=True)
                summary.append((*tag,*scores))
                for w,n in sorted(freq.items()):result.append((*tag,w,n,*z.get(w,('',''))))
    table('factor_summary.tsv','set units model types n can_split split_types covered left right objective bound proven',summary)
    table('factor_cuts.tsv','set units model code n left right',result)
if __name__=='__main__':run()
