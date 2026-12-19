"""Sensitivity to varying optical contrast, after looking at the photo gallery."""
import csv
import numpy as np
from collections import defaultdict
from repertoire import BASE, record, write

blocks=['D2','E1','E2','F3','G2','F1','H1']
rows=[]
for fn,name in [(BASE.parent/'stage38/ink/all','all'),(BASE/'motor/h1','h1_boxes')]:
    with (fn.parent/(name+'.tsv')).open() as f:
        for r,v in zip(csv.DictReader(f,delimiter='\t'),np.load(fn.with_suffix('.npz'))['x'], strict=True):
            if r['sheet'] in blocks:
                rows.append((r,v.astype(float)))
for b in blocks:
    vals=[v[129] for r,v in rows if r['sheet']==b]
    record('light',block=b,n=len(vals),median=float(np.median(vals)),low=sum(x<.3 for x in vals)/len(vals))
for mode in ['raw','no_y','contrast','contrast_no_y','bins','bins_no_y']:
    groups=defaultdict(list)
    for r,v in rows:
        if ('no_y' in mode and r['g']=='y') or ('contrast' in mode and v[129]<.3):continue
        interval=int(10*v[129]) if 'bins' in mode else 0
        groups[r['sheet'],r['p'],r['g'],r['pre'],r['post'],interval].append(v[:114])
    cells=defaultdict(lambda:defaultdict(list))
    for (b,p,g,l,r,i),vs in groups.items():
        if len(vs)<2:continue
        a=np.var(vs,axis=0,ddof=1)
        cells[b][g,l,r,i].append([sum(a[:78]),sum(a[78:])])
    for one in ['F1','H1']:
        for other in blocks[:5]:
            common=sorted(cells[one].keys() & cells[other].keys())
            by=defaultdict(list)
            for k in common:
                by[k[0]].append(np.mean(cells[one][k],axis=0)-np.mean(cells[other][k],axis=0))
            if not by:
                raise ValueError((mode,one,other))
            contour,grid=np.mean([np.mean(group,axis=0) for group in by.values()],axis=0)
            record('optics',mode=mode,block=one,other=other,types=len(by),contexts=len(common),
                   contour=float(contour),grid=float(grid),passed=int(len(by)>=4 and min(contour,grid)>0))
write()
