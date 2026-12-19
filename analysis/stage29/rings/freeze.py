"""Precompute held-out spatial predictions using ZL locus headers and clock comments only."""
from pathlib import Path
import csv, re, hashlib
DIR=Path(__file__).resolve().parent
Z=DIR.parents[2]/'data/ZL3b-n.txt'
I=DIR.parents[1]/'stage27/IT2a-n.txt'
TRAIN='f70v2 f70v1 f71r f71v'.split()
TEST='f72r1 f72r2 f72r3 f72v3 f72v2 f72v1 f73r f73v'.split()
rx=re.compile(r'^<((f\w+)\.\d+),.(Cc|Lz)>\s*(?:<!(\d\d):(\d\d)[^>]*>)?')
def predict():
    rows=[]
    for line in Z.read_text().splitlines():
        if re.match(r'^<f\w+>',line): cc=None
        m=rx.match(line)
        if not m: continue
        loc,page,kind,h,mn=m.groups()
        if page not in TRAIN+TEST or h is None: continue
        t=int(h)*60+int(mn)
        if kind=='Cc':
            cc=(loc,t)
            continue
        if cc is None: continue
        rows.append(['test' if page in TEST else 'discovery',page,cc[0],loc,cc[1],t,(t-60)%720,(t+60)%720])
    return rows
if __name__=='__main__':
    with (DIR/'targets.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['subset','page','cc','label','start_min','figure_min','lo_min','hi_min'])
        w.writerows(predict())
    with (DIR/'freeze.sha256').open('w') as f:
        for path in ['plan.md','freeze.py','targets.tsv']:
            print(hashlib.sha256((DIR/path).read_bytes()).hexdigest(),path,file=f)
