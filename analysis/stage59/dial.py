from pathlib import Path
import numpy as np,re,csv,json
from collections import Counter
D=Path(__file__).resolve().parent
A=D.parent
root=A.parent
def raw(p):
    rows={}
    for line in p.read_text().splitlines():
        m=re.match(r'^<(f57v\.3|f67v1\.\d+),...>\s*(.*)',line)
        if m:rows[m[1]]=re.sub('<![^>]*>','',m[2]).strip()
    return rows
zl=raw(root/'data/ZL3b-n.txt');it=raw(A/'stage27/IT2a-n.txt')
z=zl['f57v.3'].split('.')
assert len(z)==68
q=[z[i:i+17] for i in range(0,68,17)]
key=[next((s for s,n in Counter(t).items() if n>=3 and re.fullmatch('[a-z]',s)),None) for t in zip(*q)]
sectors=list(csv.DictReader((A/'stage39/witness/sectors.tsv').open(),delimiter='\t'))
names=[r['prev'] for r in sectors]
assert len(set(names))==17
print(q,key,names)
axes=[[int(v)-[2500,100][i%2] for i,v in enumerate(re.split('[ ,]',r['axis_prev']))] for r in sectors]
angles=np.degrees(np.unwrap(np.arctan2(np.array(axes)[:,2]-1200,1440-np.array(axes)[:,3])))
steps=np.diff(np.r_[angles,angles[0]+360])
print('angles',steps.min(),steps.max(),steps.mean())
def parse(s):
    return re.sub(r'\[[^]]*\]|@\d+;','?',s).replace(',','.').replace('<->','.')
mapping=np.array([[(offset+direction*i)%17 for i in range(17)] for direction in (1,-1) for offset in range(17)])
rng=np.random.default_rng(59)
perm=np.array([np.arange(17)]+[rng.permutation(17) for i in range(9999)])
export={}
with (D/'scores.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t',lineterminator='\n')
    out.writerow('reading rule stable best mean_best p_upper'.split())
    for book,data in [('ZL',zl),('IT',it)]:
        rays=[parse(data[n]) for n in names]
        export[book]=rays
        for label,fun in [('initial',lambda s:s[:1]),('last',lambda s:s[-1:]),('any',lambda s:s)]:
            eq=np.array([[k is not None and k in fun(s) for s in rays] for k in key],int)
            sims=np.array([eq[np.arange(17),p[mapping]].sum(1) for p in perm])
            best=sims.max(1)
            row=[book,label,sum(bool(k) for k in key),best[0],best[1:].mean(),(best>=best[0]).mean()]
            print(row);out.writerow(row)
            if label=='initial':export[book+'scores']=sims[0].tolist()
def readgeom(which):
    return [[float(r['x_preview']),float(r['y_preview']),int(r['sector']),int(r['rank'])] for r in csv.DictReader((A/f'stage32/radial/{which}.csv').open())]
export.update(key=key,q=q,axes=axes,names=names,stars=[int(r['stars']) for r in sectors],main=readgeom('main'),split=readgeom('split'))
(D/'dial.json').write_text(json.dumps(export,ensure_ascii=False))
