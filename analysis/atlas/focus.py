from pathlib import Path
import csv
from collections import defaultdict
D=Path(__file__).resolve().parent
with (D/'focus.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t')
    out.writerow('book leftEnd base d113 n113 d114 n114'.split())
    for book in ('ZL','IT'):
        with (D.parent/'modifiers'/(book+'.tsv')).open() as g:rows=list(csv.DictReader(g,delimiter='\t'))
        c=defaultdict(lambda:[0]*4)
        for r in rows:
            if r['kind']=='D' and r['page'] in ('f113v','f114r'):
                j=2*int(r['page']=='f114r')
                v=c[r['left'][-1],r['base']]
                v[j]+=int(r['bit']);v[j+1]+=1
        for key,v in sorted(c.items()):
            if v[1] and v[3]:out.writerow([book,*key,*v])
