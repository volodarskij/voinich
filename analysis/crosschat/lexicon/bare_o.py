from reverse_qo import *
from bench_edge import test
for ed in ['ZL','IT']:
 d=build(ed)
 for group in ['M','T','other']:
  print(ed,group)
  for mode in ['o','qo','both']:
   g=defaultdict(list)
   for r in d:
    if (r['q'] if r['q'] in ('M','T') else 'other')!=group:continue
    if mode=='o' and r['qo'] or mode=='qo' and r['b'].startswith('o'):continue
    g[r['p'],r['stem']].append((r['fam'],{'sh'} if r['sh'] else set()))
   print(mode,test({k:v for k,v in g.items() if len(set(t[0] for t in v))==2},'sh')[:4])
