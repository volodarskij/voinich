"""Robustness after deleting one quire from BOTH the training and evaluation pool."""
import paths as p
from iv import read
from collections import Counter
import numpy as np
def q_score(rows):
    ct=Counter((x[4],x[5]) for x in rows)
    byq={q:ct-Counter((x[4],x[5]) for x in g) for (q,),g in p.stacked(rows,[0]).items()}
    out=0
    for (q,*_),g in p.stacked([x for x in rows if x[0]!='A'],[0,1,2,3]).items():
        z=np.array([x[5] for x in g])
        if not z.std():continue
        score=np.log2([(byq[q][t,1]+1)/(byq[q][t,0]+1) for t in [v[4] for v in g]])
        out+=np.dot(z-z.mean(),score)
    return float(out)
def effect(d,tag,maps):
    sub=[r for r in d[tag] if r[0]!='A']
    out=0
    for (q,page),g in p.stacked(sub,[0,1]).items():
        c=p.couple(g,maps.get(q,maps['-']))
        out+=np.trace(c)-len(g)*c.mean()
    return float(out)
if __name__=='__main__':
    table=[]
    for ed in ('ZL','IT'):
        rows=read(ed)
        data=p.pairdata(rows)
        for omit in ['none']+sorted({u[0] for u in data['dot']}):
            d={k:[r for r in v if r[0]!=omit] for k,v in data.items()}
            maps=p.maps(d['dot'])
            entry=dict(book=ed,omit=omit,q_stem=q_score([r for r in p.qdata(rows) if r[0]!=omit]))
            for tag in ('gap','wrap','ring'):entry[tag]=effect(d,tag,maps)
            table.append(entry)
    p.save('deletion.tsv',table)
