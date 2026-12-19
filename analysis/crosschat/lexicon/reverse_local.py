from reverse_qo import *
from bench_edge import test
for ed in ['ZL','IT']:
 rows=build(ed)
 for group in ['M','T','other']:
  print(ed,group)
  d=[r for r in rows if (r['q'] if r['q'] in ('M','T') else 'other')==group]
  z=[r for r in d if r['fam']]
  if group!='other':
   for task,data in [('fam',d),('visible',z)]:
    model([{**r,'q':re.match(r'f\d+',r['p'])[0]} for r in data],task)
  for mode in ['left','right','both','fam','ok','ot','ol']:
   a=defaultdict(list)
   for r in d:
    b=r['b'].removeprefix('q')
    if mode!='fam' and not r['fam']:continue
    if mode in ('ok','ot','ol') and not b.startswith(mode):continue
    key=(r['p'],r['stem']) if mode in ('left','fam') else (r['p'],b)
    if mode=='both':key=(r['q'],(r['stem'],b))
    a[key].append((r['fam' if mode=='fam' else 'qo'],{'sh'} if r['sh'] else set()))
   a={k:v for k,v in a.items() if len(set(t[0] for t in v))==2}
   print(mode,test(a,'sh')[:4])
