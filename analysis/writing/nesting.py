"""More flexible orders after the initial test. See ORDER_PLAN.md, last section."""
from orders import *
from itertools import product
from math import factorial
from statistics import median

def layouts(mates,q,allow_reverse):
    n=len(mates)
    for o in permutations(mates):
        for split in product([0,1],repeat=n-1):
            grouping=[];start=0
            for i,b in enumerate(split+(1,)):
                if b:
                    grouping.append(o[start:i+1]);start=i+1
            if q==20 and grouping[-1][0]!=103:continue
            for flip in product([False,True] if allow_reverse else [False],repeat=n-int(q==20)):
                rev={x for x,b in zip((a for a in mates if a!=103),flip) if b}
                seq=[];descriptor=[]
                for g in grouping:
                    descriptor.append(','.join(('-' if x in rev else '')+str(x) for x in g))
                    # Each leaf is its first side and its second side IN READING ORDER.
                    for x in g:
                        seq.append((f'f{mates[x]}v',f'f{mates[x]}r') if x in rev else (f'f{x}r',f'f{x}v'))
                    for x in reversed(g):
                        seq.append((f'f{x}v',f'f{x}r') if x in rev else (f'f{mates[x]}r',f'f{mates[x]}v'))
                assert len(set(k for leaf in seq for k in leaf))==4*n
                assert q==13 or seq[-1][1]=='f116v'
                yield tuple((a[1],b[0]) for a,b in zip(seq,seq[1:])),len(grouping),' / '.join(descriptor)

def run(base):
    ps={p['panel']:p for p in readtab('panels.tsv')}
    obs=readtab('order_scores.tsv')
    outs=[]
    for q in (13,20):
        mates={int(u['lower']):int(u['higher']) for u in readtab('sheets.tsv')
               if int(u['quire'])==q and u['leaves_left']=='2'}
        n=len(mates)
        scores={}
        for src,fn in (('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')):
            words=prepared(parse(base/fn,ps))
            for unit in ('words','triples'):
                z={p:vect(words[p],unit,'all') for p in ps if ps[p]['quire']==str(q) and p!='f116v'}
                scores[src,unit]={(a,b):cosine(x,y) for a,x in z.items() for b,y in z.items() if a!=b}
        for flip in (False,True):
            vs={k:[] for k in scores};names=[];g=[]
            for e,c,u in layouts(mates,q,flip):
                names.append(u);g.append(c)
                for k,v in scores.items():
                    vs[k].append(fsum(v[edge] for edge in e)/len(e))
            m=n-int(q==20)
            assert len(g)==len(set(names))==factorial(m)*2**(n-1+(m if flip else 0))
            for (src,unit),val in vs.items():
                for group,idx in [('all',range(len(g))),('nested',[i for i,k in enumerate(g) if k==1]),
                                 ('singles',[i for i,k in enumerate(g) if k==n])]:
                    d=[val[i] for i in idx];best=max(d)
                    if flip and q==13:assert sum(abs(b-best)<1e-10 for b in d)>=2
                    if not flip and group=='singles':assert len(d)==120
                    for ldtag,o in ld[q].items():
                        name=' / '.join(map(str,o))
                        hit=val[names.index(name)]
                        initial=next(a for a in obs if (a['quire'],a['src'],a['unit'],a['part'],a['version'])==(str(q),src,unit,'all',ldtag))
                        assert abs(float(initial['observed'])-hit)<1e-7
                        if not flip and group=='singles':
                            assert abs(float(initial['mean_all'])-mean(d))<1e-7 and int(initial['rank'])==rank(d,hit)
                        outs.append(dict(quire=q,src=src,unit=unit,reverse=int(flip),scope=group,version=ldtag,ld_score=r(hit),
                            total=len(d),above=sum(v>hit+1e-10 for v in d),tied=sum(abs(v-hit)<=1e-10 for v in d),
                            in_set=int(group!='nested'),mean=r(mean(d)),median=r(median(d)),best=r(best),
                            example=names[idx[d.index(best)]],n_best=sum(abs(v-best)<=1e-10 for v in d)))
    write('order_nesting.tsv',outs)
if __name__=='__main__':run(Path(sys.argv[1]))
