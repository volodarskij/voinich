import numpy as np
from collections import defaultdict,Counter
import csv
books=defaultdict(list)
for r in csv.DictReader(open('../hide/text.tsv'),delimiter='\t'):
 books[r['book']].append([r[k].split() for k in ['query','A','B']])
def lcs(x,y,sub=False):
 a=[0]*(len(y)+1)
 for z in x:
  b=[0]
  for i,w in enumerate(y):b.append(a[i]+1 if z==w else max(b[-1],a[i+1],a[i]-sub))
  a=b
 return a[-1]
def dice(x,y):
 return 2*lcs(x,y)/(len(x)+len(y))
def fet(q,a):
 q=q[1:];a=a[1:]
 m=np.array([[dice(x,y) for y in a]for x in q])
 x=''.join(q);y=''.join(a)
 return np.array([dice(x,y),np.mean(m.diagonal()),np.mean(m.max(axis=0)),np.mean(m.diagonal()==1),np.mean(m.max(axis=0)==1),np.mean(m.diagonal()==1)*5==5, m[0,0],np.mean(m.diagonal()[1:])])
if __name__=='__main__':
 print('book nqfl ntag alp voc dble  lcs pos bag eqp eqb all first last  otherL otherP otherB otherEP otherEB')
 for b,r in books.items():
  qfl=Counter(q[0][0] for q,a,c in r)
  tag=Counter(max([a[0],c[0]],key=len)[0]for q,a,c in r)
  voc=Counter(x for row in r for w in row for x in w[1:])
  alp=set(''.join(voc))
  dble=sum(i==j for t in voc for i,j in zip(t,t[1:]))
  m=np.array([sorted([fet(q,a),fet(q,c)],key=lambda v:v[0]+v[2],reverse=True) for q,a,c in r]).mean(axis=0)
  print(b,len(qfl),len(tag),len(alp),len(voc),str(dble).rjust(2),' '.join('%3d'%round(x*100) for x in np.r_[m[0],m[1,:5]]))
