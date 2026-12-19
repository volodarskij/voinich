"""Local IVTFF, numbers and EVA. No network and no source edits."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,re
B=Path(__file__).resolve().parent
ROOT=B.parents[1]
FILES={'ZL':ROOT/'data/ZL3b-n.txt','IT':B.parent/'stage27/IT2a-n.txt'}
SIGNS='Pisces Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius'.split()
PAGES=['f70v2','f70v1 f71r','f71v f72r1','f72r2','f72r3','f72v3','f72v2','f72v1','f73r','f73v']
SIG={p:i for i,pp in enumerate(PAGES) for p in pp.split()}
SERIES={'rays67':('f67r1',8,12),'red':('f67r2',1,12),'faces':('f67r2',52,12),
        'rim':('f67v1',1,12),'rays68':('f68v2',7,12),'pipes':('f69v',4,28)}
DIGRAPHS={'ch':'C','sh':'S','ckh':'K','cth':'T','cph':'P','cfh':'F'}
def units(s,group=False):
    if group: s=re.sub('c[kptf]h|ch|sh',lambda m:DIGRAPHS[m[0]],s)
    return s
def data(ed):
    d={}
    for line in FILES[ed].read_text(encoding="utf8").splitlines():
        m=re.match(r'^<(f(?:\d+[rv]\d?|Ros)\.\d+),.(..)>(.*)',line)
        if m is None:continue
        a,k,raw=m.groups()
        raw=re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>','',raw).strip()
        # A drawing marks a space in the two-part radial captions of f68v2.
        s=re.sub(r'\[[^]]*\]|@\d+;','?',raw).replace('{','').replace('}','').replace('<->','.').replace('<~>','.')
        s=re.sub('[^a-z.,?]','?',s)
        assert a not in d
        d[a]=(k,raw,s)
    return d
def flat(s):
    return re.sub('[.,]','',s)
def source(d,series):
    p,a,n=SERIES[series]
    return [(f'{p}.{i}',flat(d[f'{p}.{i}'][2])) for i in range(a,a+n)]
def zodiac(d):
    out=[{} for _ in SIGNS]
    for a,(k,raw,s) in d.items():
        page=a.split('.')[0]
        if page in SIG and k in ('Cc','Lz'):
            out[SIG[page]][a]=s
    return out
def write(name,header,rows):
    with (B/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        h=header.split()
        w.writerow(h)
        for row in rows:
            assert len(row)==len(h),(row,h)
            w.writerow([format(x,'.11g') if isinstance(x,float) else x for x in row])
def read(name):
    with (B/name).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
if __name__=='__main__':
    for ed in FILES:
        d=data(ed);z=zodiac(d)
        print(ed,Counter(d[a][0] for side in z for a in side),[sum(map(len,map(flat,side.values()))) for side in z])
        for s in SERIES:print(s, ' '.join(t for _,t in source(d,s)))
