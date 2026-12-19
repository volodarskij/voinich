"""Independently recompute ranks, top-one rates, and primary exact p-values from the TSVs."""
from collections import defaultdict,Counter
import csv, itertools
from pathlib import Path
here=Path(__file__).resolve().parent
def load(file):
    with open(here/file) as f:
        return list(csv.DictReader(f,delimiter='\t'))

def pairs(xs):
    if not xs:
        yield []
    else:
        i,*rest=sorted(xs)
        for j in rest:
            for tail in pairs(set(rest)-{j}):
                yield [(i,j)]+tail

pages=load('pages.tsv')
assert len(pages)==len({r['page'] for r in pages})==128
bid={r['page'][:-1]:r['bifolio'] for r in pages}
assert len(bid)==64
for pre in ('','extra_'):
    edges=load(pre+'pairs.tsv')
    assert len(edges)==192
    stats=load(pre+'stats.tsv')
    for split,N in [('test',44),('search',20),('all',64)]:
        grouped=defaultdict(list)
        for edge in edges:
            if edge['split']==split or split=='all':
                grouped[edge['group']].append(edge)
                assert int(edge['pair'])==int(bid[edge['a']]==bid[edge['b']])
        for key in list(edges[0])[5:]:
            if split=='all' and key!='geometry':
                continue
            if split!='all':
                row=next(r for r in stats if r['split']==split and r['group']=='ALL' and r['model']==key and r['null']=='any')
            wins=[]; first=[]; counts=Counter({0:1})
            for g,group in grouped.items():
                scores=defaultdict(dict)
                for e in group:
                    a,b=e['a'],e['b']
                    scores[a][b]=scores[b][a]=round(float(e[key]),10)
                val={}
                for a,others in scores.items():
                    assert len(others)==len(scores)-1
                    for b,x in others.items():
                        auc=sum((x>y)+0.5*(x==y) for c,y in others.items() if c!=b)/(len(others)-1)
                        val[a,b]=int(round(auc*48))
                        if bid[a]==bid[b]:
                            wins.append(auc)
                            first.append((x==max(others.values()))/list(others.values()).count(x))
                if key=='geometry':
                    cnt=Counter(sum(val[a,b]+val[b,a] for a,b in m) for m in pairs(scores))
                    combined=Counter()
                    for a,u in counts.items():
                        for b,v in cnt.items():
                            combined[a+b]+=u*v
                    counts=combined
            assert len(wins)==N
            if split!='all':
                assert abs(float(row['auc'])-sum(wins)/N)<1e-7
                assert abs(float(row['top1'])-sum(first)/N)<1e-7
            if key=='geometry':
                tail=sum(freq for value,freq in counts.items() if value>=round(48*sum(wins)))
                if split!='all':
                    assert sum(counts.values())==int(row['assignments'])
                    assert abs(float(row['auc_p'])-tail/sum(counts.values()))<1e-10
                print(split,'geometry',sum(wins)/N,tail,'/',sum(counts.values()),'top1',sum(first)/N)
print('OK')
