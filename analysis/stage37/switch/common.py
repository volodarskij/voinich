from pathlib import Path
import sys,re,hashlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from iv import read
sys.path.pop(0)
from collections import Counter,defaultdict

def leaf(row):
    return int(re.match('f([0-9]+)',row.p)[1])

def isp(row):
    key=('switch37/'+str(leaf(row))).encode('ascii')
    return int(hashlib.sha256(key).hexdigest(),16)%3==0

def rows(pilot=True,book='ZL',join=False):
    return [r for r in read(book,join) if isp(r)==pilot]

def paras(rows):
    out=[]
    prev=None
    for r in rows:
        if r.kind!='P0' or r.marker=='=': prev=None;continue
        if r.start: out.append([r]);prev=r
        elif prev and not prev.end and prev.p==r.p and r.marker=='+':
            out[-1].append(r);prev=r
        else:prev=None
    return out
