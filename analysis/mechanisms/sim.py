import numpy as np,random,re,unicodedata,csv,math
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
P=Path(__file__).resolve().parent
D=33
def save(name,h,r):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(r)
def source():
 a=dict(np.load(P.parent/'states/lines.npz'));src=[];target=defaultdict(list)
 for i,l in enumerate(a['lens']):
  w=a['W'][i,:l];line=[]
  for x in np.split(a['X'][i,:l],np.flatnonzero(np.diff(w))+1):
   t=bytes(x.astype('uint8')) if min(x)>1 else None
   line.append(t)
   if a['split'][i]!=2 and t:src.append(t)
  if a['split'][i]==2:target[a['pages'][i]].append(line)
 return src,list(target.values()),a['signs']
src,target,signs=source()
sizes=[sum(bool(w) for row in page for w in row) for page in target];N=sum(sizes)
def inject(s):
 it=iter(s);return [[[next(it) if w else None for w in row] for row in page] for page in target]
def text(lang):
 v=(P.parent.parent/'data/ref'/(lang+'.txt')).read_text(errors='ignore')
 v=unicodedata.normalize('NFKD',v.casefold()).encode('ascii','ignore').decode()
 return re.findall('[a-z]+',v)[700:-800]
langs=['latin','italian','german','english']
texts=[text(l) for l in langs] if (P.parent.parent/'data/ref/latin.txt').exists() else []
def units(w):
 # Keep each vowel as one nucleus. Bind final consonants to last unit.
 a=re.findall('[^aeiouy]*[aeiouy]',w)
 if not a:return [w]
 a[-1]+=w[sum(map(len,a)):]
 return a
@lru_cache(None)
def encode(i,mode):
 rows=[units(w) if mode=='syllable' else list(w) for w in texts[i]]
 count=Counter(c for w in rows[:len(rows)//2] for c in w)
 tokens=sorted({c for w in rows for c in w},key=lambda v:(-count[v],v))
 def code(j):
  if mode=='letters':return bytes([1+j])
  if mode=='variable':
   if j<12:return bytes([1+j])
   j-=12;return bytes([13+j//5,1+j%5])
  if j<5:return bytes([1+j])
  j-=5
  if j<18*24:return bytes([6+j//24,1+j%24])
  j-=18*24
  assert j<24**3
  return bytes([24,1+j//576,1+j//24%24,1+j%24])
 book={v:code(j) for j,v in enumerate(tokens)}
 codes=set(book.values());assert len(codes)==len(tokens) and all(t[:j] not in codes for t in codes for j in range(1,len(t)))
 return [b''.join(book[c] for c in w) for w in rows]
def roles():
 ix={s:i for i,s in enumerate(signs)};r=[[],[],[]];v=[[],[],[]]
 with open(P.parent/'grammar/slots_rules.tsv') as f:
  for t in csv.DictReader(f,delimiter='\t'):
   if '?' in t['part']:continue
   j=int(t['role']);s=t['part'];r[j].append(b'' if s=='∅' else bytes(ix[c] for c in s.split('.')));v[j].append(float(t['probability']))
 return r,v
parts,weights=roles()
def edit(a,b):
 if a==b or abs(len(a)-len(b))>1:return False
 if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
 if len(a)>len(b):a,b=b,a
 i=next((i for i in range(len(a)) if a[i]!=b[i]),len(a))
 return a[i:]==b[i+1:]
@lru_cache(None)
def graph():
 vocab=Counter(src);pool=defaultdict(set);result={}
 for s in vocab:
  for i in range(len(s)):pool[s[:i]+s[i+1:]].add(s)
 for s in vocab:
  c=set(pool[s])
  for i in range(len(s)):
   h=s[:i]+s[i+1:];c.update(pool[h])
   if h in vocab:c.add(h)
  options=sorted(t for t in c if edit(s,t))
  result[s]=(options,[vocab[t] for t in options])
 return result
def generate(name,lang,seed,hold):
 rng=random.Random(seed)
 if name in ('letters','syllable','variable'):
  rows=encode(lang,name);middle=len(rows)//2
  start=rng.randrange(middle if hold else 0,(len(rows) if hold else middle)-N+1)
  return rows[start:start+N]
 if name=='table':
  return list(map(b''.join,zip(*(rng.choices(a,weights=b,k=N) for a,b in zip(parts,weights)))))
 if name=='iid':return rng.choices(src,k=N)
 strength=float(name[4:])/100
 out=[]
 for page in target:
  hist=[]
  for row in page:
   for w in row:
    if w:
     val=rng.choice(src)
     if hist and rng.random()<strength:
      b=rng.choice(hist[-8:]);opts,ws=graph()[b]
      if opts:val=rng.choices(opts,weights=ws)[0]
     out.append(val);hist.append(val)
 return out
def entropy(arr):
 p=arr[arr>0]/arr.sum();return -(p*np.log2(p)).sum()
def evaluate(book):
 first=[];second=[];near=[];far=[]
 for page in book:
  a=[w for row in page for w in row if w];m=len(a)//2;first.extend(a[:m]);second.extend(a[m:])
  near.extend((x,y) for row in page for x,y in zip(row,row[1:]) if x and y)
  far.extend(zip(a,a[16:]))
 allw=first+second
 flat=np.frombuffer(b''.join(allw),np.uint8).astype(int)
 strings=[np.frombuffer(b'\0'+w+b'\0',np.uint8).astype(int) for w in allw]
 def grams(ss,order):
  z=np.concatenate([np.lib.stride_tricks.sliding_window_view(t,order) for t in ss if len(t)>=order])
  return np.bincount(z@(D**np.arange(order-1,-1,-1)),minlength=D**order).reshape(-1,D)
 # bigram conditional entropy with boundaries
 b=grams(strings,2)
 h=entropy(b)-entropy(b.sum(1))
 train=strings[:len(first)]
 u=grams(train,2);v=grams(train,3)
 base=u.sum(0)+.5;base=base/base.sum()
 def smooth(count,prior):
  weight=4+(count>0).sum(1,keepdims=True)
  return (count+weight*prior)/(count.sum(1,keepdims=True)+weight)
 one=smooth(u,base);two=smooth(v,np.tile(one,(D,1))).reshape(D,D,D)
 # candidate likelihood: factors touched by the missing symbol
 known=set(first)
 data=np.array([(a[i-2] if i>1 else -1,a[i-1],a[i],a[i+1],a[i+2] if i+2<len(a) else -1,int(w not in known)) for w,a in zip(second,strings[len(first):]) for i in range(1,len(a)-1)])
 l2,l,y,r,r2,new=data.T;g=np.arange(1,D)
 q=np.where(l2[:,None]<0,one[l,1:],two[l2,l,1:])*two[l[:,None],g,r[:,None]]
 q*=np.where(r2[:,None]<0,1,two[g,r[:,None],r2[:,None]])
 q/=q.sum(1,keepdims=True)
 correct=q.argmax(1)+1==y;loss=-np.log2(q[np.arange(len(y)),y-1])
 def rates(pairs):
  return np.mean([x==y for x,y in pairs]),np.mean([edit(x,y) for x,y in pairs])
 exact,ed=rates(near);ex0,ed0=rates(far)
 return [len(flat)/N,entropy(np.bincount(flat)),h,len(set(allw))/N,exact-ex0,ed-ed0,correct.mean(),loss.mean(),correct[new==1].mean(),loss[~correct].mean()]
fields='length H1 Hnext diversity repeatLift editLift accuracy bits novelAccuracy errorBits'.split()
models=['letters','syllable','variable','table','copy30','iid']
def batch(task):
 model,i=task;lang=i%3 if i<60 else 3
 stream=generate(model,lang,9317+i,i>=60)
 assert len(stream)==N
 return [model,i,langs[lang] if model in models[:3] else '-',*evaluate(inject(stream))]
if __name__=='__main__':
 from multiprocessing import Pool
 print(N,sizes,[len(t) for t in texts],evaluate(target),flush=True)
 with Pool(6) as p:rows=p.map(batch,[(m,i) for m in models for i in range(90)])
 save('runs','model run lang '+' '.join(fields),rows)
