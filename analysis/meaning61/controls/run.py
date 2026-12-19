"""Restoration of paired gaps under matched length and matched edges."""
import random, math, json, gzip, csv
from collections import Counter,defaultdict
books=json.load(gzip.open('inputs.gz'))
def tokens(section):
 return [w for rows in section.values() for row in rows for w in row if w]
def synthetic(book,kind):
 rng=random.Random(61007);offset=0
 abc=sorted(set(''.join(tokens(book[0])+tokens(book[1]))))
 rename=dict(zip(abc,abc[::-1]));index={c:i for i,c in enumerate(abc)}
 def change(w):
  nonlocal offset
  if kind=='rename':return ''.join(rename[c] for c in w)
  out=''
  for c in w:
   out+=abc[(index[c]+[2,7,0,9,13,5,1][offset%7])%len(abc)];offset+=1
  return out
 def page(rows):
  bank=defaultdict(list)
  for row in rows:
   for w in row:bank[(len(w),w[:1],w[-1:])].append(w)
  for v in bank.values():rng.shuffle(v)
  out=[]
  for row in rows:
   line=[];middle=rng.choice('bcde')
   for j,w in enumerate(row):
    if not w:y=''
    elif kind=='edgeShuffle':y=bank[(len(w),w[0],w[-1])].pop()
    elif kind=='positive':
     if j%2==0:
      middle=rng.choice('bcde');y=middle
     else:y='a'+middle+'a'
    else:y=change(w)
    line.append(y)
   out.append(line)
  return out
 return [{p:page(lines) for p,lines in sec.items()} for sec in book]
def features(x,y):
 return [(x[-1:],y[:1]),(x[-2:],y[:2]),(x,y)]
def sample(test,level,seed=1061,start=1):
 rng=random.Random(seed+level)
 for p,rows in test.items():
  g=defaultdict(list)
  for j,row in enumerate(rows):
   for i in range(start,len(row)-1,2):
    l,w,r=row[i-1:i+2]
    if w and l and r:
     key=(len(w),w[0],w[-1]) if level else len(w)
     g[key].append((j,i,l,w,r))
  for group in g.values():
   rng.shuffle(group)
   for a,b in zip(group[::2],group[1::2]):
    if a[3]!=b[3]:yield p,a,b
def evaluate(book,tag,seed=1061,start=1,levels=(0,1)):
 train,test=book;counts=[Counter() for _ in range(3)]
 for rows in train.values():
  for row in rows:
   for l,r in zip(row,row[1:]):
    if l and r:
     for c,key in zip(counts,features(l,r)):c[key]+=1
 def score(t,w):
  _,_,l,_,r=t
  z=[(2*c[x]+1)*(2*c[y]+1) for c,x,y in zip(counts,features(l,w),features(w,r))]
  return z[0],math.prod(z)
 for level in levels:
  obs=[]
  for p,a,b in sample(test,level,seed,start):
   v,w=a[3],b[3];av,bw,aw,bv=score(a,v),score(b,w),score(a,w),score(b,v)
   signs=[]
   for j in [0,1]:
    d=av[j]*bw[j]-aw[j]*bv[j];signs.append((d>0)-(d<0))
   obs.append((p,*signs))
   if tag in ['ZL','IT']:pairs.writerow([tag,level,p,*a,*b,*signs])
  if level:assert all(s==0 for p,s,t in obs)
  yield obs
def summarize(k,level,v):
 n=len(v);hit=sum(t>0 for p,s,t in v);loss=sum(t<0 for p,s,t in v);m=hit+loss
 p=sum(math.comb(m,i) for i in range(hit,m+1))/(1<<m)
 return [k,level,n,hit,loss,n-m,round(.5+.5*sum(s for _,s,t in v)/n,6),round(.5+.5*(hit-loss)/n,6),f'{p:.6g}']
if __name__=="__main__":
 with open('pairs.tsv','w') as f,open('profile.tsv','w') as dst:
  pairs=csv.writer(f,delimiter='\t');pairs.writerow('book edges page row1 i1 left1 word1 right1 row2 i2 left2 word2 right2 edgeDecision fullDecision'.split())
  out=csv.writer(dst,delimiter='\t');out.writerow('book edges n correct wrong tie borderAcc fullAcc signP'.split())
  for label,book in books.items():
   variants=['source']+(['rename','period7','edgeShuffle'] if label in ['ZL','IT','english','latin','italian','german','french','spanish'] else [])+(['positive'] if label=='ZL' else [])
   for mode in variants:
    tag=label if mode=='source' else label+'_'+mode
    s=list(evaluate(book if mode=='source' else synthetic(book,mode),tag))
    if mode=='source':base=s
    if mode=='rename':assert base==s
    for level,v in enumerate(s):
     row=summarize(tag,level,v);out.writerow(row)
     if mode=='positive':assert row[-2]>.85
     if mode=='source' and label in ('ZL','IT'):
      t=[r for r in v if r[0][:4] in ['f113','f114']]
      out.writerow(summarize(tag+'_113_114',level,t))
    if mode=='source':print(tag,*map(lambda x:len(tokens(x)),book))
