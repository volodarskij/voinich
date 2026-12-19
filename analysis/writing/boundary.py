"""Exploratory boundary check. See ORDER_PLAN.md."""
from orders import *

def strict(d):
    words=defaultdict(list)
    for a in d.values():
        if a['tag'] not in ('P0','P1'):continue
        txt=plain(a['_src'],bench=True)
        words[a['panel']].append([s for s in txt.replace('~','.').replace('|','.').split('.') if s.isalpha() and s.islower()])
    return words

def run(folder):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    source_hashes={p['filename']:p['sha256'] for p in readtab('inputs.tsv')}
    baseline=readtab('order_scores.tsv')
    res=[]
    for q in (13,20):
        mates={int(u['lower']):int(u['higher']) for u in readtab('sheets.tsv')
               if int(u['quire'])==q and u['leaves_left']=='2'}
        n=len(mates)
        current=tuple(mates)+tuple(reversed(mates.values()))
        variants=[o+(103,) for o in permutations(tuple(mates)[1:])] if q==20 else list(permutations(mates))
        def flat(o):return tuple(j for a in o for j in (a,mates[a]))
        for code,fn in (('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')):
            assert sha256((folder/fn).read_bytes()).hexdigest()==source_hashes[fn]
            raw=parse(folder/fn,panels)
            for space,fnc in [('split',prepared),('strict',strict)]:
                t=fnc(raw)
                for unit in ('words','triples'):
                    for mode in ('full','end_start','start_end'):
                        p={}
                        for l in current:
                            for side in 'rv':
                                k=f'f{l}{side}'
                                if k=='f116v':continue
                                lines=t[k]
                                m=max(1,len(lines)//3)
                                if mode!='full':
                                    lines=lines[:m] if (side=='r')==(mode=='end_start') else lines[-m:]
                                p[k]=vect(lines,unit,'all')
                        assert all(p.values())
                        sims={(a,b):cosine(p[f'f{a}v'],p[f'f{b}r']) for a in current if a!=116 for b in current if a!=b}
                        def score(v):return mean(sims[a,b] for a,b in zip(v,v[1:]))
                        def boundary(o):return mean(sims[mates[a],b] for a,b in zip(o,o[1:]))
                        vals={o:score(flat(o)) for o in variants}
                        mutable={o:boundary(o) for o in variants}
                        for name,o in ld[q].items():
                            rr=rank(vals.values(),vals[o])
                            assert rr==rank(mutable.values(),mutable[o])
                            if space=='split' and mode=='full':
                                old=next(a for a in baseline if (a['quire'],a['src'],a['unit'],a['part'],a['version'])==(str(q),code,unit,'all',name))
                                assert rr==int(old['rank']) and r(vals[o])==float(old['observed']) and r(score(current))==float(old['bound'])
                            res.append(dict(quire=q,src=code,unit=unit,space=space,mode=mode,version=name,observed=r(vals[o]),
                              bound=r(score(current)),mean_all=r(mean(vals.values())),rank=rr,total=len(vals),
                              boundary_only=r(mutable[o]),boundary_mean=r(mean(mutable.values())),best=opt(max(vals,key=vals.get))))
    write('order_boundaries.tsv',res)

if __name__=='__main__':run(Path(sys.argv[1]))
