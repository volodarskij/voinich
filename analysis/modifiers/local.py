import csv
from collections import defaultdict
import numpy as np
from pathlib import Path
D=Path(__file__).parent
with (D/'local.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t')
    out.writerow('book stream pairs lag1 expected p'.split())
    for book in ('ZL','IT'):
        rows=list(csv.DictReader((D/(book+'.tsv')).open(),delimiter='\t'))
        for stream in ('Q','D','QD'):
            groups=defaultdict(list);r=[];idx=[]
            for row in rows:
                if row['kind'] not in stream:continue
                g=groups[row['segment']]
                if g:idx.append(len(r))
                g.append(len(r));r.append(float(row['R']))
            rng=np.random.default_rng(59)
            x=np.tile(r,(1000,1)).astype('f')
            for g in groups.values():
                if len(g)>=2:x[1:,g]=rng.permuted(x[1:,g],axis=1)
            i=np.array(idx)
            v=(x[:,i]*x[:,i-1]).mean(1)
            out.writerow([book,stream,len(i),v[0],v[1:].mean(),(1+sum(v[1:]>=v[0]))/1000])
