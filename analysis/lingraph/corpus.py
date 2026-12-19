from pathlib import Path
from collections import Counter
import csv,random
D=Path(__file__).resolve().parent
BASE=D.parents[1]
EX=D.parent/'experts'
EDS=['ZL','IT']
SEEDS=[173,521,937]
def read(path):
    with open(path,encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))
def write(p,rows):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)
def rows(ed,part):
    return {r['id']:r['words'].split() for r in read(EX/f'data/{ed}_{part}_gold.tsv')}
def inputs():
    a,b=[rows(ed,'train') for ed in EDS]
    counts=[Counter(w for words in t.values() for w in words[1:-1]) for t in (a,b)]
    words=sorted(w for w,n in (counts[0]&counts[1]).items() if len(w)>=2 and n>=12)
    assert len(words)==154
    keys=[key for key,ws in a.items() if b.get(key)==ws and len(ws)>2]
    gen=random.Random(81973)
    slots=[]
    for key in gen.sample(keys,512):
        ws=a[key];j=gen.randrange(1,len(ws)-1)
        slots.append(dict(id=key,position=j+1,source=ws[j],left=''.join(ws[:j])[-10:],right=''.join(ws[j+1:])[:10],line=' '.join(ws)))
    return words,slots
if __name__=='__main__':
    words,slots=inputs()
    write(D/'out/slots.tsv',slots)
    print(len(words),len(slots))
