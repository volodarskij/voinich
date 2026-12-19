"""Sensitivity to the definition of novel. Check against all readable within-line P0 adjacencies."""
from predict import *
from corpus import pages
import csv
def strict(ed):
    all_pairs={}
    for p in pages(ed):
        if p['q']!='T':continue
        for line in p['lines']:
            for a,b in zip(line['words'],line['words'][1:]):
                if a and b:all_pairs.setdefault(tuple(sorted((a,b))),set()).add(p['id'][:-1])
    with (D/(ed+'.tsv')).open() as f:
        rows=[r for r in csv.DictReader(f,delimiter='\t') if r['d']=='1' and not int(r['seen'])]
    keep=[r for r in rows if all_pairs[tuple(sorted((r['a'],r['b'])))]=={r['leaf']}]
    return [dict(ed=ed,scope=scope,n=len(rr),correct=sum(float(r['joint'])>.5 for r in rr),
            acc=np.mean([float(r['joint'])>.5 for r in rr]),ties=sum(float(r['joint'])==.5 for r in rr))
            for scope,rr in [('train',rows),('all_P0',keep)]]
if __name__=='__main__':write(D/'strict.tsv',strict('ZL')+strict('IT'))
