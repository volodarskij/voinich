"""Family search prefiltered by label occurrence and tested on prose."""
from merge import info, save, corpus, single_labels, Counter, defaultdict
from transfer import prose
from itertools import combinations
from functools import lru_cache
import math
import numpy as np

@lru_cache(None)
def feats(w):
    result={'='+w}
    for size in range(1,min(4,len(w))+1):
        result.update(('^'+w[:size],w[-size:]+'$'))
        if size<=3:
            result.update('~'+w[i:i+size] for i in range(len(w)+1-size))
    return result

def filter_families(labels):
    occurrences=defaultdict(list)
    totals=Counter()
    for p,k,t,w in labels:
        if t not in ('Ln','Lt','Lc','Lf'):continue
        side='B' if t in ('Ln','Lt') else 'H'
        totals[side]+=1
        for feat in feats(w):
            occurrences[feat].append((p,k,t,w,side,info(p)['bifolio']))
    candidates=[]
    for feat,items in sorted(occurrences.items()):
        for side,other in (('B','H'),('H','B')):
            target=[r for r in items if r[4]==side]
            if len(set(r[2] for r in target))!=2 or len(set(r[5] for r in target))<2:continue
            if len(target)*totals[other]<2*(len(items)-len(target))*totals[side]:continue
            candidates.append((side,feat,items))
    return candidates

def compare(mode,candidates,words,skip):
    excluded={k.split('.')[0] for k,(t,ws) in corpus('ZL').items() if t in ('Ln','Lt')}
    series=defaultdict(list)
    for p,ws in words.items():
        m=info(p)
        if m['section'] not in ('B','H') or m['language']!='B' or m['hand']!='2':continue
        if skip and p in excluded:continue
        series[m['section'],m['bifolio']].extend(ws)
    sheets=sorted(series)
    n=sum(a=='B' for a,b in sheets)
    assert n>0 and n<len(sheets)
    signs=np.array([1. if a=='B' else -1. for a,_,_ in candidates])
    X=np.zeros((len(sheets),len(candidates)),int)
    totals=np.array([len(series[s]) for s in sheets])
    for i,sh in enumerate(sheets):
        counts=Counter(f for w in series[sh] for f in feats(w))
        X[i,:]=[counts[f] for a,f,r in candidates]
    cond=np.array([[float(i in rows) for i in range(len(sheets))] for rows in combinations(range(len(sheets)),n)])
    means=X/totals[:,None]
    diff=(cond/n-(1-cond)/(len(sheets)-n))@means*signs
    z=diff/np.where(diff.std(axis=0)>1e-10,diff.std(axis=0),1.)
    maxz=z.max(axis=1)
    out=[]
    for i,(side,f,items) in enumerate(candidates):
        c=Counter(r[2] for r in items)
        out.append((mode,'no_LnLt' if skip else 'all',side,f,c['Ln'],c['Lt'],c['Lf'],c['Lc'],len(set(r[3] for r in items)),
                    X[:n,i].sum(),totals[:n].sum(),X[n:,i].sum(),totals[n:].sum(),
                    round(means[:n,i].mean(),6),round(means[n:,i].mean(),6),round(z[0,i],5),
                    len(cond),round(np.mean(z[:,i]>=z[0,i]-1e-10),7),round(np.mean(maxz>=z[0,i]-1e-10),7),
                    ','.join(r[1] for r in items)))
    rows=[]
    for (a,b),total,vector in zip(sheets,totals,X):
        for (side,f,items),x in zip(candidates,vector):rows.append((mode,int(skip),side,f,a,b,x,total,round(x/total,6)))
    return sorted(out,key=lambda r:-r[15]),rows

def contrast(mode,labels,words,f):
    data=defaultdict(list)
    for p,k,t,w in labels:
        if t in ('Ln','Lt'):data[p,len(w)].append(w)
    score=0;mu=0; expected=0
    null=np.ones(1)
    comparisons=0;all_labels=0
    for (p,l),ws in data.items():
        pool=[w for w in words[p] if len(w)==l]
        a=sum(f in feats(w) for w in ws)
        b=sum(f in feats(w) for w in pool)
        L=len(ws);K=a+b;N=L+len(pool)
        if not pool:continue
        comparisons+=len(pool);all_labels+=L
        score+=a; mu+=L*K/N; expected+=L*b/len(pool)
        pmf=[math.comb(K,i)*math.comb(N-K,L-i)/math.comb(N,L) for i in range(L+1)]
        null=np.convolve(null,pmf)
    assert abs(null.sum()-1)<1e-8
    return (mode,f,all_labels,comparisons,score,round(expected,5),round(mu,5),round(null[:score+1].sum(),7),round(null[score:].sum(),7))

def run():
    labels=list(single_labels(1,''))
    candidates=filter_families(labels)
    out=[];rows=[];ex=[]
    for mode in ('ZL','IT','ZL+'):
        words=prose(mode)
        for skip in [False,True]:
            x,y=compare(mode,candidates,words,skip)
            out.extend(x); rows.extend(y)
        for f in sorted({'edy$','=otedy'}|{f for a,f,r in candidates if a=='B'}):ex.append(contrast(mode,labels,words,f))
    save('families.tsv','mode test direction family Ln Lt Lf Lc distinct_forms n_bath total_bath n_herb total_herb mean_bath mean_herb z permutations p p_max lines',out)
    save('by_sheet.tsv','mode exclude_label_pages direction family section sheet hits n proportion',rows)
    save('matched.tsv','mode family usable_labels P_slots observed_labels expected_P expectation_pooled p_low p_high',ex)
    print(Counter(r[0] for r in candidates))

if __name__=='__main__':run()
