"""Exploratory alternative metrics. This is not a replication of LD26. See ORDER_PLAN.md."""
from extract import readtab,write,Path,sys,Counter,defaultdict,sha256
from layout import parse,plain,SEP
from math import sqrt,fsum
from itertools import permutations
from statistics import median

# Smaller folio number of each bifolium, in the order of Layfield and Davis, Tables 14 and 15.
ld={13:{"LD14":(77,78,75,76,79),"LD15":(76,77,79,75,78)},20:{"LD14":(105,104,106,107,108,103)}}
def mean(x):
    y=list(x)
    return fsum(y)/len(y)
def cosine(c,d):
    assert c and d
    return sum(v*d[k] for k,v in c.items())/sqrt(sum(v*v for v in c.values())*sum(v*v for v in d.values()))
def rank(v,s):
    return 1+sum(x>s+1e-10 for x in v)
def r(x):
    return round(x,8)
def opt(o):
    return ' '.join(map(str,o))
def prepared(d):
    words=defaultdict(list)
    for a in d.values():
        if a['tag'] not in ('P0','P1'):continue
        txt=plain(a['_src'],bench=True)
        words[a['panel']].append([s for s in SEP.split(txt)[::2] if s.isalpha() and s.islower()])
    return words
def vect(lines,unit,part):
    words=[t for i,line in enumerate(lines,1) if part=='all' or i%2==int(part=='odd') for t in line]
    return Counter(words if unit=='words' else [w[i:i+3] for w in words for i in range(len(w)-2)])
def run(folder):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    source_hashes={p['filename']:p['sha256'] for p in readtab('inputs.tsv')}
    outlines=[];scores=[];trials=[];paired=[];splits=[];edges=[]
    for q in (13,20):
        # The four pages of one unfolded sheet in a fixed orientation.
        mates={int(u['lower']):int(u['higher']) for u in readtab('sheets.tsv')
               if int(u['quire'])==q and u['leaves_left']=='2'}
        forward=tuple(mates);n=len(mates)
        left=tuple(mates)[1:] if q==20 else forward
        tail=(103,) if q==20 else ()
        variants=[t+tail for t in permutations(left)]
        assert len(variants)==120 and all(x in variants for x in ld[q].values())
        current=forward+tuple(reversed(list(mates.values())))
        def flat(o):return tuple(j for a in o for j in (a,mates[a]))
        assert current==tuple(sorted(current)) and all(sorted(flat(o))==list(current) for o in variants)
        for tag,lows in dict(bound=forward,**ld[q]).items():
            seq=current if tag=='bound' else flat(lows)
            orig={13:{'bound':.461,'LD14':.517,'LD15':.494},20:{'bound':.438,'LD14':.526}}
            outlines.append(dict(quire=q,version=tag,folds=' '.join(f'{a}/{mates[a]}' for a in lows),
                                 leaves=opt(seq),paper_score=orig[q][tag],source='LD26'))
        for code,fn in (('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')):
            assert sha256((folder/fn).read_bytes()).hexdigest()==source_hashes[fn]
            t=prepared(parse(folder/fn,panels))
            for unit in ('words','triples'):
                full={}
                base=dict(quire=q,src=code,unit=unit)
                for part in ('all','odd','even'):
                    p={f'f{l}{s}':vect(t[f'f{l}{s}'],unit,part) for l in current for s in 'rv' if f'f{l}{s}'!='f116v'}
                    assert all(p.values())
                    # All possible orientations from a verso to a recto.
                    sims={(a,b):cosine(p[f'f{a}v'],p[f'f{b}r']) for a in current if a!=116 for b in current if a!=b}
                    assert len(sims)==(len(current)-1)*(len(current)-int(q==20))
                    def score(v):
                        assert v[-1]==116 or q==13
                        return mean(sims[a,b] for a,b in zip(v,v[1:]))
                    def mutable(o):return mean(sims[mates[a],b] for a,b in zip(o,o[1:]))
                    between=mean(sims[a,mates[a]] for a in mates)
                    perm=[mean(sims[a,b] for a,b in zip(mates,bs)) for bs in permutations(mates.values())]
                    paired.append(dict(**base,part=part,folds=n,observed=r(between),mean_all=r(mean(perm)),rank=rank(perm,between),total=len(perm)))
                    fixed=score(current)
                    s={o:score(flat(o)) for o in variants}
                    full[part]=s
                    for o,x in s.items():
                        z=(between*n+mutable(o)*(n-1))/(n*2-1)
                        assert abs(x-z)<1e-10
                        trials.append(dict(**base,part=part,order=opt(o),avg=r(x),boundary_only=r(mutable(o)),rank=rank(s.values(),x)))
                    for name,o in ld[q].items():
                        scores.append(dict(**base,part=part,version=name,observed=r(s[o]),bound=r(fixed),mean_all=r(mean(s.values())),
                           median_all=r(median(s.values())),min_all=r(min(s.values())),max_all=r(max(s.values())),
                           rank=rank(s.values(),s[o]),total=len(s),beat_bound=sum(x>fixed+1e-10 for x in s.values()),
                           boundary_only=r(mutable(o)),boundary_mean=r(mean(mutable(x) for x in s))))
                    if part=='all':
                        for tag,v in dict(bound=current,**{name:flat(o) for name,o in ld[q].items()}).items():
                            for a,b in zip(v,v[1:]):
                                edges.append(dict(**base,version=tag,left=f'f{a}v',right=f'f{b}r',
                                    on_same_sheet=int(mates.get(a)==b),score=r(sims[a,b])))
                for train,test in [('odd','even'),('even','odd')]:
                    z,w=full[train],full[test]
                    best=next(o for o in variants if z[o]>=max(z.values())-1e-10)
                    splits.append(dict(**base,train=train,test=test,selection=opt(best),train_score=r(z[best]),
                       test_score=r(w[best]),test_mean=r(mean(w.values())),test_rank=rank(w.values(),w[best]),total=len(w)))
    for n,rows in dict(outlines=outlines,scores=scores,trials=trials,halves=splits,paired=paired,edges=edges).items():
        write('order_'+n+'.tsv',rows)
if __name__=="__main__":run(Path(sys.argv[1]))
