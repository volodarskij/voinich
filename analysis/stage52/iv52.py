"""Read IVTFF 2.0 loci. Unknown readings are placeholders, never joined over."""
import re
from pathlib import Path
from dataclasses import dataclass
B=Path(__file__).resolve().parent
ROOT=B.parents[1]
FILES={'ZL':ROOT/'data/ZL3b-n.txt','IT':B.parent/'stage27/IT2a-n.txt'}
@dataclass
class Row:
    q:str
    p:str
    line:int
    kind:str
    marker:str
    lang:str
    ill:str
    hand:str
    start:bool
    end:bool
    words:list
    cuts:list
    raw:str
    @property
    def name(self):return self.p+'.'+str(self.line)
def read(book='ZL',join=False):
    rows=[]
    for s in FILES[book].read_text().splitlines():
        if re.match(r'^<(?:f\d+[rv]\d?|fRos)>',s):
            meta=dict(re.findall(r'\$([A-Z])=(\w)',s))
        m=re.match(r'^<((?:f\d+[rv]\d?|fRos))\.(\d+),(.)(..)>(.*)',s)
        if not m: continue
        p,i,mark,kind,t=m.groups()
        t=re.sub('<![^>]*>','',t).strip()
        x=re.sub('<[%$]>','',t)
        x=re.sub(r'\[[^\]]*\]','?',x).replace('{','').replace('}','')
        if join:x=x.replace(',','')
        a=re.split(r'(<->|<~>|[.,]|\s+)',x.strip('., '))
        words=[w if re.fullmatch('[oeaydiklrtnqshcpfmg]+',w) else '' for w in a[::2]]
        rows.append(Row(meta['Q'],p,int(i),kind,mark,*[meta.get(k,'-') for k in 'LIH'],
                        '<%>' in t,'<$>' in t,words,a[1::2],t))
    return rows
