import json,numpy as np,csv,collections as co
R,T=json.load(open('data.json'))
def vec(l):
 a=[w for w in l if '?' not in w]
 return np.array([len(l)/4,np.mean(list(map(len,a))) if a else 4,sum(w.endswith('y') for w in a)/max(len(a),1)*2])
def align(r,ref):
 a=list(map(vec,r.values()));b=list(map(vec,ref.values()))
 n,m=len(a),len(b);d=np.full((n+1,m+1),np.inf);d[0,0]=0;prev={}
 for i in range(n+1):
  for j in range(m+1):
   if i+j==0:continue
   choices=[]
   if i:choices.append((d[i-1,j]+1.5,i-1,j))
   if j:choices.append((d[i,j-1]+1.5,i,j-1))
   if i*j:choices.append((d[i-1,j-1]+np.linalg.norm(a[i-1]-b[j-1]),i-1,j-1))
   d[i,j],*prev[i,j]=min(choices)
 i,j=n,m;slots=['-']*m;ins=[[] for _ in range(m+1)]
 while i+j:
  u,v=prev[i,j]
  if u<i:
   if v<j:slots[v]=list(r)[u]
   else:ins[j].insert(0,list(r)[u])
  i,j=u,v
 return d[n,m],slots,ins
ref=min(R,key=lambda t:sum(align(r,t)[0] for r in R))
print('medoid',list(ref))
def table(name,rows):
 with open(name+'.tsv','w') as f:csv.writer(f,delimiter='\t').writerows(rows)
A=[align(r,ref) for r in R]
table('aligned',[['start','distance',*ref,'insertions_by_gap']]+[[next(iter(r)),d,*s,json.dumps(i)] for r,(d,s,i) in zip(R,A)])
print('coverage',*[sum(s[j]!='-' for d,s,i in A) for j in range(len(ref))])
print('insertions',*[sum(bool(i[j]) for d,s,i in A) for j in range(len(ref)+1)])
def context(records):
 c=co.defaultdict(lambda:co.defaultdict(set))
 for r in records:
  for k,l in r.items():
   for a,b,d in zip(['^']+l,l,l[1:]+['$']):
    if '?' not in a+b+d and (a,d)!=('^','$'):c[a,d][b].add(next(iter(r)))
 return c
c=context(R);t=context(T);rows=[]
for (a,d),v in c.items():
 if len(v)>1 and len(set.union(*v.values()))>1:
  for w in v:rows.append([a,d,w,len(v[w]),len(t[a,d][w])])
table('alternatives',[['left','right','word','train_records','test_records']]+rows)
print('frames',len(set((a,d) for a,d,*_ in rows)),sum(sum(bool(n) for x,y,w,h,n in rows if (x,y)==k)>=2 for k in set((a,d) for a,d,*_ in rows)))
# Leave one out record cache, vocabulary open to visible context
freq=co.Counter(w for r in R for l in r.values() for w in l if '?' not in w)
def pos(i,n):return 0 if i==0 else 2 if i==n-1 else 1
pc=[co.Counter(w for r in R for l in r.values() for i,w in enumerate(l) if pos(i,len(l))==p and '?' not in w) for p in range(3)]
def prior(p,w):return (pc[p][w]+20*freq[w]/freq.total())/(pc[p].total()+20)
best=[max(freq,key=lambda w:prior(p,w)) for p in range(3)]
tot=np.zeros(5,int);pages=co.defaultdict(lambda:np.zeros(5,int))
short=co.defaultdict(lambda:np.zeros(5,int))
for r in T:
 counts=co.Counter(w for l in r.values() for w in l if '?' not in w)
 for k,l in r.items():
  for i,w in enumerate(l):
   if '?' in w:continue
   p=pos(i,len(l))
   def guess(c):return min([best[p]]+list(c),key=lambda x:(-c[x]-20*prior(p,x),x))
   a=counts-co.Counter([w]);b=counts-co.Counter(l)
   v=[1,w==best[p],w==guess(a),w==guess(b),w in a]
   tot+=v;pages[k[:4]]+=v
   if len(r)<=6:short[k[:4]]+=v
print('cache',tot)
print('by folio',list(map(list,np.array(list(pages.values())).tolist())))
rng=np.random.default_rng(56)
for cap in [100,6]:
 a=np.array(list(pages.values())) if cap==100 else np.array(list(short.values()))
 b=a[rng.integers(len(a),size=(10000,len(a)))].sum(1)
 print(cap,a.sum(0),np.percentile((b[:,2]-b[:,1])/b[:,0],[2.5,97.5]))
print('replicated',[(a,d,[w for x,y,w,h,n in rows if (x,y)==(a,d) and n]) for a,d in sorted(set((x,y) for x,y,*_ in rows)) if sum(bool(n) for x,y,w,h,n in rows if (x,y)==(a,d))>=2])
