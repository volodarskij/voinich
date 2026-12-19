from pathlib import Path
import json,re,csv
D=Path(__file__).resolve().parent
a={r['id']:r for r in json.loads((D/'articles.json').read_text())}
p=json.loads((D/'plates.json').read_text())
m=(D/'mapping.txt').read_text().split()
assert len(m)==len(p)==180 and len(a)==326
k=set()
with (D/'links.tsv').open('w') as f:
 print('plate','caption','ref','title','primary','single',sep='\t',file=f)
 for i,(r,j) in enumerate(zip(p,m)):
  assert r['id']==f'P{i//9+1:02}.{i%9+1}'
  title=a[j.lstrip('?')]['label'] if j!='-' else ''
  head=re.split(r' or ',r['label'])[0].rstrip('.')
  single=''.join(re.findall('[a-z]+',head.lower())) if ' ' not in head else ''
  print(r['id'],r['label'],j,title,head,single,sep='\t',file=f)
  if j.isdigit(): assert j not in k;k.add(j)
print('direct',len(k),'unresolved',m.count('-'),'tentative',sum(t.startswith('?') for t in m))
