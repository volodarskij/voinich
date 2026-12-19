from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from source import *
C=B/'count'
def prediction(tag,p,l,choices,rows):
 counts=Counter()
 for r in rows:
  if r.p!=p or str(r.line)==l or not r.kind.startswith('P'):continue
  for w in r.words:
   m=re.fullmatch('(.*)a(i*)n',w)
   if m and not m[1].endswith('d'):counts[1+len(m[2])]+=1
 best=[v for v in choices if counts[v]==max(counts[u]for u in choices)]
 return {tag:(best[0] if len(best)==1 else '-'),tag+'1234':','.join(str(counts[v])for v in range(1,5))}
def evaluate():
 raw=load(C/'index.tsv')
 rows={k:read(k)for k in ('ZL','IT')}
 table=[]
 for r in raw:
  p,l,i=r['id'].split('.')
  a,b=int(r['kZL'])+1,int(r['kIT'])+1
  if a==b:continue
  table.append(dict(tag=r['tag'],id=r['id'],ZL=a,IT=b,base=min([a,b],key=lambda x:abs(x-3)),**prediction('pageZL',p,l,[a,b],rows['ZL']),**prediction('pageIT',p,l,[a,b],rows['IT'])))
 write(C/'prediction.tsv',table)
 if not (C/'eye.tsv').exists()or not(C/'ink.tsv').exists():return
 ab=[{r['tag']:r for r in load(C/(name+'.tsv'))}for name in ('eye','ink')]
 results=[]
 for r in raw:
  a,b=[t[r['tag']]for t in ab];x,y=int(a['count']),int(b['count'])
  high=x==y and a['confident']==b['confident']=='1'
  results.append(dict(tag=r['tag'],id=r['id'],type='control'if r['ZL']==r['IT']else'disputed',ZL=int(r['kZL'])+1,IT=int(r['kIT'])+1,A=x,B=y,both=x if high else'-'))
 write(C/'score.tsv',results)
 for group in ('control','disputed'):
  s=[r for r in results if r['type']==group]
  print(group,len(s),'A=B',sum(r['A']==r['B']for r in s),'high',sum(r['both']!='-'for r in s))
  for key in ['ZL','IT']:print(key,*(sum(r[t]==r[key]for r in s)for t in ['A','B','both']))
if __name__=='__main__':evaluate()
