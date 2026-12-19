"""Recheck the three explicit environments of EMS (2017); distinguish sign-initial from word 1."""
from test import *
from follow import MC
def main(b):
 rows=[];tot=defaultdict(Counter)
 for r in read(b,True):
  if r.kind!='P0':continue
  for i,w in enumerate(r.words):
   for j,c in enumerate(w):
    if c not in 'kt':continue
    for name,predicate in [('after l',j>0 and w[j-1]=='l'),('qoXe',j>=2 and w[j-2:j]=='qo' and w[j+1:j+2]=='e'),('line first',i==j==0 and not r.start),('later',j==0 and i>0),('first word internal',j>0 and i==0 and not r.start)]:
     if predicate:tot[name][c]+=1
   if not w.startswith(('k','t')) or w.count('k')+w.count('t')!=1 or re.search('p|f',w) or (not i and r.start):continue
   rows.append((r.p,'*'+w[1:],i==0,r.q,w.startswith('t'),r.name,i+1,w,r.hand,r.lang))
 print(b)
 for name,c in sorted(tot.items()):print(name,c['t'],c.total(),round(c['t']/c.total(),4))
 for level in ('page','quire','hand'):
  group=defaultdict(list)
  for j,r in enumerate(rows):group[r[{'page':0,'quire':3,'hand':8}[level]],r[1],r[9]].append(j)
  x=MC(group,rows,n=9999);idx=[i for i,z in enumerate(rows) if z[2]]
  z=(x[:,idx]>0).sum(1);m=np.where((x[:,idx]!=x[0,idx]).any(0))[0]
  print(level,'lines',len(idx),'t',z[0],'mean',z[1:].mean(),'p upper',np.mean(z>=z[0]),'vary',len(m),'t vary',sum(rows[idx[i]][4] for i in m))
  if level=='page':
   with (D/(b+'_first.tsv')).open('w') as f:
    print('first','form','other','all_companions',sep='\t',file=f)
    for k in m:
     r=rows[idx[k]];other=[rows[i] for i in group[r[0],r[1],r[9]] if not rows[i][2] and rows[i][4]!=r[4]]
     print(r[5],r[7],other[0][5]+' '+other[0][7] if other else '-',','.join(rows[i][5]+'/'+str(rows[i][6])+'='+rows[i][7] for i in group[r[0],r[1],r[9]]),sep='\t',file=f)
if __name__=='__main__':
 for b in FILES:main(b)
