"""Small, lossless subset of the order comparison for the offline viewer."""
from orders import *

def run(base):
    ps={p['panel']:p for p in readtab('panels.tsv')}
    trials=readtab('order_trials.tsv')
    edges={}
    for q in (13,20):
        mates={int(u['lower']):int(u['higher']) for u in readtab('sheets.tsv')
               if int(u['quire'])==q and u['leaves_left']=='2'}
        s=set()
        current=tuple(mates)+tuple(reversed(mates.values()))
        s.update(zip(current,current[1:]))
        for o in permutations(mates):
            if q==20 and o[-1]!=103:continue
            v=tuple(j for a in o for j in (a,mates[a]))
            s.update(zip(v,v[1:]))
        for code,fn in (('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')):
            t=prepared(parse(base/fn,ps))
            for unit in ('words','triples'):
                z={p:vect(t[p],unit,'all') for p in ps if ps[p]['quire']==str(q) and p!='f116v'}
                scores={(a,b):cosine(z[f'f{a}v'],z[f'f{b}r']) for a,b in s}
                for a,b in sorted(s):
                    edges.setdefault((q,a,b),dict(quire=q,left=a,right=b,joined=int(mates.get(a)==b)))[code+'_'+unit]=scores[a,b]
                for x in trials:
                    if (x['quire'],x['part'],x['src'],x['unit'])!=(str(q),'all',code,unit):continue
                    o=tuple(map(int,x['order'].split()))
                    v=tuple(j for a in o for j in (a,mates[a]))
                    assert r(mean(scores[a,b] for a,b in zip(v,v[1:])))==float(x['avg'])
    write('order_view.tsv',list(edges.values()))
if __name__=='__main__':run(Path(sys.argv[1]))
