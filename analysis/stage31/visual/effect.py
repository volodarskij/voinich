from get import *
sys.path.insert(0,str(B/'alternation'))
from test import sample
# Measures the effect of replacing only those 40 indications, without overwriting either source.
for herb in (False,True):
 rows,edges=sample('ZL',herb)
 idx={(r[5],r[6]-1):i for i,r in enumerate(rows)}
 key={t['id']:t for t in json.loads((D/'key.json').read_text())}
 x=[z[4] for z in rows];y=x.copy();sw=[]
 for c in tsv(D/'review.tsv'):
  if c['role']=='trial' and c['image']!='-' and c['image']!=c['ZL']:
   z=key[c['id']]
   if (z['row'],z['position']) not in idx:continue
   j=idx[z['row'],z['position']];y[j]=not y[j];sw.append(z['row'])
 def score(a):
  by=defaultdict(list)
  for j,r in enumerate(rows):by[r[:2]].append(j)
  p={g:sum(a[k] for k in group)/len(group) for g,group in by.items()}
  n=sum(a[i]==a[j] for i,j in edges);e=0
  for i,j in edges:
   u,v=p[rows[i][:2]],p[rows[j][:2]];e+=u*v+(1-u)*(1-v)
  return n,round(e,2),round(n-e,2)
 print('H' if herb else 'non-H','edits',len(sw),'raw obs,expect,delta',score(x),'reviewed',score(y),sw)
