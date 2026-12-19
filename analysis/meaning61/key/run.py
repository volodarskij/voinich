from collections import defaultdict, Counter
from itertools import permutations
from fractions import Fraction
from statistics import mean
import csv
def rows(book):
 D=defaultdict(list)
 with open('data.tsv') as f:
  for r in csv.DictReader(f,delimiter='\t'):
   if r['book']==book:D[r['panel'],r['row']].append(r)
 for (p,n),items in sorted(D.items()):
  j=[r for r in items if r['role']=='Lc' and r['text']]
  a=[r for r in sorted(items,key=lambda r:float(r['order'])) if r['role']=='Lf' and r['text']]
  if len(j)!=1 or len(a)<2:continue
  yield dict(panel=p,row=n,query=j[0]['locus'],word=j[0]['text'],labels=[r['text'] for r in a],
             complete=all(r['text'] for r in items),quire='O' if p.startswith(('f88','f89')) else 'S')
def read(r,rule):
 chars=''.join(w[0 if rule.startswith('first') else -1] for w in r['labels'])
 return chars[::-1] if rule.endswith('RL') else chars
def distance(x,y,size=False):
 if size:return Fraction(abs(len(x)-len(y)),max(len(x),len(y)))
 d=list(range(len(y)+1))
 for i,a in enumerate(x):
  b=[i+1]
  for j,c in enumerate(y):b.append(min(d[j+1]+1,b[j]+1,d[j]+(a!=c)))
  d=b
 return Fraction(d[-1],max(len(x),len(y)))
def grade(test,rule,size=False):
 panels=defaultdict(list);exact=0;null=Counter({0:1});win=0;total=0
 for r in test:panels[r['panel']].append(r)
 for p,items in panels.items():
  A=[]
  for r in items:
   ds=[distance(r['word'],read(s,rule),size) for s in items]
   A.append([2*sum(e>d for e in ds)+ds.count(d)-1 for d in ds])
  n=len(A)
  win+=sum(a[i] for i,a in enumerate(A));total+=n*(n-1)
  dist=Counter(sum(A[i][j] for i,j in enumerate(perm)) for perm in permutations(range(n)))
  conv=Counter()
  for k,v in null.items():
   for l,w in dist.items():conv[k+l]+=v*w
  null=conv
 nullp=sum(y for x,y in null.items() if x>=win)/sum(null.values())
 exact=sum(distance(r['word'],read(r,rule),size)==0 for r in test)
 return f'n={len(test)} exact={exact} meanError={float(mean(distance(r["word"],read(r,rule),size) for r in test)):.4f} pairWin={win/2}/{total} p={nullp:.5f} permutations={sum(null.values())}'
rules=['firstLR','firstRL','lastLR','lastRL']
def learn(train):
 ds=[mean(distance(r['word'],read(r,t)) for r in train) for t in rules]
 print('fit',dict(zip(rules,[round(float(d),5) for d in ds])))
 return rules[ds.index(min(ds))]
with open('pred.tsv','w') as f:
 out=csv.writer(f,delimiter='\t');out.writerow('book quire panel row query complete labels predicted actual distance'.split())
 for book in ['ZL','IT']:
  data=list(rows(book));S=[r for r in data if r['quire']=='S'];O=[r for r in data if r['quire']=='O']
  if book=='ZL':key=learn(O)
  print(book,key)
  for name,subset in [('O',O),('S',S),('Scomplete',[r for r in S if r['complete']])]:
   if subset:print(name,grade(subset,key))
  print('S lengths',grade(S,key,True));print('S reverse',grade(S,rules[rules.index(key)^1]))
  for r in data:
   y=read(r,key)
   out.writerow([book,*[r[k] for k in ('quire','panel','row','query','complete')],' '.join(r['labels']),y,r['word'],float(distance(y,r['word']))])
  O1=[dict(r,word=read(r,'firstLR')) for r in O];S1=[dict(r,word=read(r,'firstLR')) for r in S]
  t=learn(O1);print('control',t,grade(S1,t));print('control lengths',grade(S1,t,True))
  assert t=='firstLR' and all(read(r,t)==r['word'] for r in S1)
