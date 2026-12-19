from iv import *
from collections import defaultdict, Counter
import csv
result=[];cases=[]
for ed in FILES:
 rows=[r for r in read(ed) if r.kind in ('P0','P1')]
 for pre,post in [(0,2),(0,3),(1,1)]:
  g=defaultdict(list)
  for i,t in enumerate(rows):
   for j,w in enumerate(t.words):
    if not w:continue
    a=t.words[j-pre:j] if j>=pre else (rows[i-1].words[-1:] if i and rows[i-1].p==t.p else [])
    v=a+t.words[j+1:j+1+post]
    if len(v)==pre+post and all(v):g[tuple(v)].append((t.name,j,w,t.start))
  hits=[(u,v) for ls in g.values()for u in ls if u[1]==0 and u[2].startswith('p') and u[3] for v in ls if v[1] and u[0]!=v[0]]
  result.append([ed,pre,post,len(hits),len(set(u[0]for u,v in hits)),len([(u,v)for u,v in hits if u[2]==v[2]]),len([(u,v) for u,v in hits if u[2][1:]==v[2]])])
  for u,v in hits:cases.append([ed,pre,post,u[0],u[2],v[0],v[1]+1,v[2],int(u[2][1:]==v[2])])
for name,head,rows in [('pilot','book pre post pairs sources same drop',result),('places','book pre post source head target k word drop',cases)]:
 with (B/(name+'.tsv')).open('w')as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(head.split());w.writerows(rows)
