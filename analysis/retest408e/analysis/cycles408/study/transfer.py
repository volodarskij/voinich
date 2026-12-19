"""Drop both test drawings before estimating either codebook.
Evaluate only labels. Each trial reassigns unused cells by a new sample without replacement.
"""
from corpus import *
from ambiguity import ABC,titles
from residual import parses
import random,itertools,math
def match_choices(pool,cuts,pages,clear):
    # First try an unbroken example per page; do not use labels on the hidden drawings.
    prefs={p:sorted([q for q in pool if pg(q)==p],key=lambda q:(q not in clear,int(q.split('.')[-1]))) for p in pages}
    def recurse(i,found,left,right):
        if i==len(pages):return found
        p=pages[i]
        for a in prefs[p]:
            x,y=cuts[glyphs(pool[a])]
            if x not in left and y not in right:
                r=recurse(i+1,found|{p:a},left|{x},right|{y})
                if r:return r
    return recurse(0,{},set(),set())
def learn(training,clear,pages):
    from factor import problem
    freq=Counter(map(glyphs,training.values()))
    scores,cuts=problem(freq,unique=True,limit=250)
    assert parses(cuts)==0 and len(cuts)==len(freq)
    assert scores[-1] and max(scores[5:7])<=69
    chosen=match_choices(training,cuts,pages,clear)
    assert len(chosen)==10
    return (scores,cuts,chosen)
def preparebook(cuts,pool,chosen,names):
    words=names.split()
    banks=[]
    for j in (0,1):
        ordered=sorted(set(v[j] for v in cuts.values()))
        fixed={cuts[glyphs(pool[q])][j]:words[SIG[p]][j] for p,q in chosen.items()}
        assert len(fixed)==10
        free=sorted(set(ordered)-set(fixed));c=Counter(fixed.values())
        available=[ch for k in range(3) for ch in ABC if k>=c[ch]]
        assert len(available)>=len(free)
        banks.append((fixed,free,available))
    return banks
def fill(config,rng=None):
    out=[]
    for fixed,free,choices in config:
        u=choices[:] # includes unfilled locations, leave unused letters unused
        if rng:rng.shuffle(u)
        out.append(fixed|dict(zip(free,u)))
    return out
def report(tag,heldout,training,hidden,scores,cuts,chosen):
    banks=[preparebook(cuts,training,chosen,t) for t in titles]
    product={x+y:(x,y) for x in {u for u,v in cuts.values()} for y in {v for u,v in cuts.values()}}
    assert len(product)==scores[5]*scores[6] and all(product[w]==pair for w,pair in cuts.items())
    test={a:product[glyphs(w)] for a,w in hidden.items() if glyphs(w) in product}
    obs={};rows=[];tables=[];tallies=[]
    for title,book,tgt in zip(('signs','months'),banks,titles):
        rng=random.Random(9660+int(tag)*2+int(title=='months'))
        words=tgt.split();counts=Counter()
        for trial in range(2000):
            maps=fill(book,rng if trial else None)
            solved=set()
            for a,(x,y) in test.items():
                answer=maps[0][x]+maps[1][y]
                if answer==words[SIG[pg(a)]][:2]:solved.add(pg(a))
                if not trial:obs[a,title]=answer
            if trial:counts[len(solved)]+=1
            else:
                fixed_value=len(solved)
                for j,lib in enumerate(maps):
                    for k,v in sorted(lib.items()):
                        tables.append((tag,title,j,k,v,int(k in book[j][0])))
        possible=set()
        for a,(x,y) in test.items():
            first,second=tgt.split()[SIG[pg(a)]][:2]
            if all((part in fixed and fixed[part]==letter) or (part not in fixed and letter in choices)
                   for part,letter,(fixed,free,choices) in zip([x,y],[first,second],book)):
                possible.add(pg(a))
        # Simultaneous feasibility across both hidden pages with one completion.
        possible_both=0
        for a,b in itertools.product(*(sorted(a for a in test if pg(a)==q) for q in heldout)):
            compatible=True
            for j,(fixed,_,choices) in enumerate(book):
                trial=fixed.copy()
                for addr in [a,b]:
                    key=test[addr][j];letter=words[SIG[pg(addr)]][j]
                    if trial.setdefault(key,letter)!=letter:compatible=False
                if max(Counter(trial.values()).values(),default=0)>3:compatible=False
            if compatible:possible_both=1;break
        assert possible_both or fixed_value<2
        tallies.append((tag,','.join(heldout),title,len(training),len(set(training.values())),scores[5],scores[6],len(hidden),len(test),sum(1 for a in test if glyphs(hidden[a]) not in cuts),fixed_value,counts[0],counts[1],counts[2],sum(counts[k] for k in range(fixed_value,3)),len(possible),possible_both))
    for a,w in hidden.items():
        rows.append((tag,a,w,int(glyphs(w) in cuts),*test.get(a,('','')),obs.get((a,'signs'),''),obs.get((a,'months'),'')))
    return rows,tables,tallies

def run():
    pools=groups();pool=pools['agree'];answers=[];tables=[];summaries=[];fitted=[];trainsets=[]
    for i,heldout in enumerate(itertools.product(*[q.split() for q in core.PAGES[1:3]]),1):
        train={a:w for a,w in pool.items() if pg(a) not in heldout}
        single={a for a in pools['one'] if pg(a) not in heldout}
        pages=[p for p in SIG if p not in heldout]
        scores,cuts,chosen=learn(train,single,pages)
        print(i,heldout,scores,flush=True)
        for a,w in train.items():trainsets.append((i,a,w,*cuts[glyphs(w)],int(a in chosen.values())))
        for p,a in chosen.items():fitted.append((i,p,a,train[a],*cuts[glyphs(train[a])]))
        hidden={a:w for a,w in pool.items() if pg(a) in heldout}
        rows,letters,main=report(i,heldout,train,hidden,scores,cuts,chosen)
        answers+=rows;tables+=letters;summaries+=main
        table('unseen_training.tsv','id address raw left right pinned',trainsets)
        table('unseen_assignments.tsv','id page address raw left right',fitted)
        table('unseen_codes.tsv','id candidate side output letter required',tables)
        table('unseen_readings.tsv','id address raw in_training left right signs months',answers)
        table('unseen_summary.tsv','id held candidate train types left right test split newly_split hit random0 random1 random2 random_ge free_targets free_both',summaries)
if __name__=='__main__':run()
