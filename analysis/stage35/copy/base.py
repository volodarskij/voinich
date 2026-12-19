"""Common reading and split, ZL by default. From here run python3 ..."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source import *
import numpy as np
PILOT=set('A1 B2 C3 D4 E1 F2 G3 H2 M3 O2 Q1 S2 T2 T5'.split())
def data(pilot=True,book='ZL',join=False):
    return [r for r in read(book,join) if r.kind in ('P0','P1') and fol(r.p) and ((fol(r.p)['bifolio'] in PILOT)==pilot)]
def freq(rows):
    print(len(rows),Counter(r.hand for r in rows),Counter(r.lang for r in rows))
    for k in ('all','end','mid'):
        words=Counter(w for r in rows for i,w in enumerate(r.words) if k=='all' or (i==len(r.words)-1)==(k=='end'))
        print(k,sum(words.values()),[(w,c) for w,c in words.most_common() if w.startswith('da')][:30])
        print(Counter(w[w.rindex('a'):] for w in words.elements() if 'a' in w).most_common(20))
        print(Counter(w[:w.rindex('a')] for w in words.elements() if 'a' in w and w[w.rindex('a'):] in {'ain','aiin','am','ar','al'}).most_common(30))
if __name__=='__main__':freq(data())
