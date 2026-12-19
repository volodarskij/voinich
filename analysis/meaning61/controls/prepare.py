"""Rebuild self-contained inputs from the local project with python3 -B prepare.py."""
import re, json, sys, itertools, gzip, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'stage30'))
from iv import read
def layout(ed):
 pages={};q={}
 for l in read(ed):
  if l.kind=='P0':
   pages.setdefault(l.p,[]).append(l.words);q[l.p]=l.q
 train=[p for p in pages if q[p]!='T'];n=0
 for i,p in reversed(list(enumerate(train))):
  n+=sum(bool(w) for row in pages[p] for w in row)
  if n>=12500:break
 return [{p:pages[p] for p in train[i:]},{p:pages[p] for p in pages if q[p]=='T'}]
data={ed:layout(ed) for ed in ('ZL','IT')}
meta=[]
def source(path):
 meta.append(str(path.relative_to(root.parent))+'\t'+hashlib.sha256(path.read_bytes()).hexdigest())
 return path.read_text()
for f in [root/'stage30/iv.py',root/'stage27/IT2a-n.txt',root.parent/'data/ZL3b-n.txt']:source(f)
for lang in ['latin','italian','french','english','german','spanish']:
 s=source(root.parent/'data/ref'/f'{lang}.txt')
 words=re.findall(r'[^\W\d_]+',s.lower())
 it=iter(words[1000:])
 data[lang]=[{p:[[next(it) if w else '' for w in row] for row in rows] for p,rows in section.items()} for section in data['ZL']]
for model in ['feedback','copy','neural']:
 for i in range(3):
  d=json.loads(source(root/'reverse/books/ZL'/model/f'{i:02}.json'))
  data[model+str(i)]=[{p:d[p] for p in section} for section in data['ZL']]
Path('sources.tsv').write_text('input\tsha256\n'+'\n'.join(meta)+'\n')
# Natural texts are used only through a permutation of letters. Store corpus slices as abstract symbols.
for lang in ['latin','italian','french','english','german','spanish']:
 mapping={}
 for section in data[lang]:
  for rows in section.values():
   for row in rows:
    for i,w in enumerate(row):
     row[i]=''.join(mapping.setdefault(c,chr(65+len(mapping))) for c in w)
Path('inputs.gz').write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
