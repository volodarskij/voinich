import numpy as np,json,collections as co,csv
train,test=json.load(open('data.json'))
C=co.Counter(w for r in train for l in r.values() for w in l if '?' not in w)
V=list(C);idx={w:i for i,w in enumerate(V)};u=np.array(list(C.values()))/sum(C.values())
def pos(j,n):return 0 if not j else 2 if j==n-1 else 1
def encode(r):
 w=[];p=[];s=[]
 for l in r.values():
  s.append(len(w));w.extend(l);p.extend(pos(i,len(l)) for i in range(len(l)))
 return np.array([idx.get(x,-1) for x in w]),np.array(p),s+[len(w)]
P=np.tile(20*u,(3,1));length=[[] for _ in range(3)]
for r in train:
 x,p,_=encode(r);np.add.at(P,(p[x>=0],x[x>=0]),1)
 for j,l in enumerate(r.values()):length[pos(j,len(r))].append(len(l))
P/=P.sum(1,keepdims=True);med=list(map(lambda a:int(np.median(a)),length))
def norm(a):return a/a.sum(-1,keepdims=True)
class Model:
 def __init__(self,z,k):
  self.z=z;self.k=k;n=z*k;g=np.random.default_rng(113)
  self.pi=np.ones(n)/n
  self.A=norm(g.uniform(.5,1.5,(2,n,n))*self.mask())
  self.E=norm(P[:,None,:]*g.uniform(.2,2,(3,n,len(V))))
 def mask(self):
  a=np.repeat(np.arange(self.z),self.k)
  return np.stack([a[:,None]==a,np.ones((len(a),len(a)))])
 def fb(self,x,p):
  e=self.E[p,:,x].copy();e[x<0]=1
  f=np.empty_like(e);b=f.copy();f[0]=self.pi;b[-1]=1
  for i in range(1,len(x)):
   f[i]=norm(f[i-1]*e[i-1])@self.A[int(p[i]==0)]
  for i in range(len(x)-2,-1,-1):
   b[i]=self.A[int(p[i+1]==0)]@norm(b[i+1]*e[i+1])
  return f,b,e
 def fit(self):
  for epoch in range(20):
   a=.2*self.mask();h=np.tile(8*P[:,None,:],(1,len(self.pi),1));start=np.full_like(self.pi,.2)
   for r in train:
    x,p,_=encode(r);f,b,e=self.fb(x,p);g=norm(f*b*e);start+=g[0]
    ok=x>=0;np.add.at(h,(p[ok],slice(None),x[ok]),g[ok])
    left=norm(f[:-1]*e[:-1]);right=b[1:]*e[1:]
    for j in range(2):
     m=(p[1:]==0)==j;l=left[m];v=right[m];v=v/((l@self.A[j])*v).sum(1,keepdims=True)
     a[j]+=self.A[j]*(l.T@v)
   self.pi=norm(start);self.E=norm(h)
   if self.z>1:
    # line transition and entry word state conditional on destination line state
    t=a[1].reshape(self.z,self.k,self.z,self.k)
    a[1]=(norm(t.sum((1,3)))[:,None,:,None]*norm(t.sum((0,1)))[None,None,:,:]).repeat(self.k,1).reshape(a[1].shape)
   self.A=norm(a)
 def predict(self,x,p):
  f,b,_=self.fb(x,p);return np.einsum('ij,ijk->ik',norm(f*b),self.E[p])
models=[Model(1,9),Model(3,3)]
for m in models:m.fit()
def pred(x,p):
 return [np.tile(u,(len(p),1)),P[p]]+[m.predict(x,p) for m in models]
def edit(a,b):
 d=list(range(len(b)+1))
 for i,x in enumerate(a):
  row=[i+1]
  for j,y in enumerate(b):row.append(min(row[-1]+1,d[j+1]+1,d[j]+(x!=y)))
  d=row
 return d[-1]
names=['freq','position','flat','hier']
rows=[];out=csv.writer(open('examples.tsv','w'),delimiter='\t');out.writerow(['line','actual','masked_words','masked_line','unknown_length'])
for r in test:
 x,p,s=encode(r);Q=pred(x,p)
 for j,(key,l) in enumerate(r.items()):
  a,b=s[j:j+2];m=med[pos(j,len(r))];xx=x.copy();xx[a:b]=-1
  # Only the masked region can be influenced by the requested line prediction
  L=pred(xx,p)
  pp=np.r_[p[:a],[pos(i,m) for i in range(m)],p[b:]]
  U=pred(np.r_[x[:a],np.full(m,-1),x[b:]],pp)
  def decode(q):return [V[i] for i in q.argmax(1)]
  out.writerow([key,' '.join(l),*[' '.join(decode(q)) for q in [Q[-1][a:b],L[-1][a:b],U[-1][a:a+m]]]])
  for h in range(4):
   w=decode(Q[h][a:b]);y=decode(L[h][a:b]);z=decode(U[h][a:a+m])
   ok=np.array(['?' not in t for t in l]);known=x[a:b]>=0
   bits=-np.log2(Q[h][a:b][known,x[a:b][known]]).sum()
   rows.append([key[:4],len(r),names[h],ok.sum(),known.sum(),sum(np.array(w)==l),bits,sum(np.array(y)==l),int(ok.all()),int(y==l),int(z==l),edit(z,l) if ok.all() else 0,len(l)*int(ok.all())])
with open('scores.tsv','w') as file:
 c=csv.writer(file,delimiter='\t');c.writerow('folio size model readable known wordHits bits lineHits clean exactKnown exactUnknown edits tokens'.split());c.writerows(rows)
for cap in [100,6]:
 agg=[]
 for name in names:
  t=np.array([np.sum([r[3:] for r in rows if r[0]==page and r[1]<=cap and r[2]==name],0) for page in sorted(set(r[0] for r in rows))])
  agg.append(t);n,k,w,h,l,c,e,f,d,b=t.sum(0)
  print(cap,name,n,k,c,e,f,*(round(i,6) for i in [w/n,h/k,l/n,d/b]))
 boot=np.random.default_rng(114).integers(len(t),size=(10000,len(t)))
 def rate(t):
  v=t[boot].sum(1);return v[:,2]/v[:,0]
 for i in [1,2]:print('hier minus',names[i],np.percentile(rate(agg[-1])-rate(agg[i]),[2.5,97.5]))
print('median lengths',med)
x,p,s=encode(test[0])
for m in models:
 q=m.predict(x,p)
 assert np.allclose(q.sum(1),1)
 for i in [0,5,len(x)-1]:
  xx=x.copy();xx[i]=-1
  assert np.allclose(m.predict(xx,p)[i],q[i])
