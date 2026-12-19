from pathlib import Path
import numpy as np,csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
def load(b):
    meta={r.name:r for r in read(b)}
    with (D.parent/'modifiers'/(b+'.tsv')).open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
    for r in rows:
        t=meta[r['page']+'.'+r['line']]
        r.update(hand=t.hand,ill=t.ill,pos='start' if r['word']=='2' else 'end' if int(r['word'])==len(t.words) else 'mid')
    return rows
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)
def fold(q):return (ord(q)-65)%4
