"""Image-to-label generalization by relative choice, always conditional on a physical row."""
from iv import read,B
import csv,collections,itertools
import numpy as np
from types import SimpleNamespace as NS
from collections import defaultdict, Counter
def tab(n):
 with (B/(n+'.tsv')).open() as f:
  return {r['locus']:NS(**r) for r in csv.DictReader(f,delimiter='\t')}
a,b,g=map(tab,['annot_a','annot_b','geometry'])
assert set(a)==set(b)=={l for l in g if g[l].x0}
attrs=['leaf','root','green','red','split']
def summary():
 print('total',len(g),'with coordinates',len(a))
 for c in ['row','kind','green','red','split','confidence']:
  v=[(getattr(a[l],c),getattr(b[l],c)) for l in a]
  ok=[(x,y) for x,y in v if '?' not in (x,y)]
  pa=np.mean([x==y for x,y in ok]);pe=sum(Counter(x for x,y in ok)[k]*n for k,n in Counter(y for x,y in ok).items())/len(ok)**2
  print(c,'agreed',sum(x==y for x,y in ok),'of',len(ok),'kappa %.3f'%((pa-pe)/(1-pe)), Counter(v))
 z={r.name:r for r in read(join=True)};it={r.name:r for r in read('IT',join=True)}
 print('Lc/Lf vs class A/B',Counter((z[l].kind,a[l].kind,b[l].kind) for l in a))
 rep=defaultdict(list)
 for l,r in z.items():
  if r.kind=='Lf' and all(r.words):rep[''.join(r.words)].append(l)
 with (B/'repeats.tsv').open('w') as f:
  print('ZL','locus','IT','A [kind green red split conf]','B',sep='\t',file=f)
  for s,ls in rep.items():
   if len(ls)<2:continue
   for l in ls:
    print(s,l,it[l].raw if l in it else '-',*[''.join([v[l].kind,v[l].green,v[l].red,v[l].split,v[l].confidence]) if l in v else '-' for v in [a,b]],sep='\t',file=f)
def samples(book='ZL',views='ab',panel=False,exclude=()):
 z={r.name:r for r in read(join=True)};txt={r.name:r for r in read(book,join=True)}
 byrow=defaultdict(list);items=[]
 for l in a:
  if z[l].kind!='Lf' or l not in txt or g[l].scan in exclude:continue
  points=[v[l] for v in ([a,b] if views=='ab' else [a] if views=='a' else [b])]
  def agree(k):
   t={getattr(v,k) for v in points}
   return t.pop() if len(t)==1 else '?'
  x,y,u,v=[int(getattr(g[l],k)) for k in ('x0','y0','x1','y1')]
  row=agree('row');kind=agree('kind')
  if row=='?': continue
  o=NS(loc=l,q=z[l].q,grp=(z[l].p,'panel' if panel else row),x=(x+u)/2,y=(y+v)/2,w=u-x,h=v-y,kind=kind,scan=g[l].scan)
  byrow[o.grp].append(o)
  if kind not in ('R','M','L') or any(t.confidence=='L' for t in points):continue
  if not all(txt[l].words) or not txt[l].words: continue
  o.txt=''.join(txt[l].words)
  o.f=[int(kind in ('M','L')),int(kind in ('M','R'))]+[int(agree(k)) if agree(k) in ('1','0') else -1 for k in attrs[2:]]
  items.append(o)
 for row in byrow.values():
  mid=np.median([v.y for v in row])
  for i,v in enumerate(sorted(row,key=lambda u:u.x)):
   v.xy=[v.w,v.h,i/max(len(row)-1,1),v.y-mid]
 return sorted(items,key=lambda v:(v.q,v.grp,v.x))
def textvec(seq):
 feats=[]
 for w in seq:
  s='^'+w+'$'
  feats.append({s[i:i+k] for k in (1,2,3) for i in range(len(s)-k+1)})
 vis={t:i for i,t in enumerate(sorted(set.union(*feats)))}
 V=np.zeros((len(seq),len(vis)))
 for i,f in enumerate(feats):V[i,[vis[t] for t in f]]=1/np.sqrt(len(f))
 return V
def group(items):
 d=defaultdict(list)
 for i,v in enumerate(items):d[v.grp].append(i)
 return list(d.values())
def arr(items):
 return np.array([v.f for v in items])
def contrasts(items):
 C=np.zeros((len(items),5));sizes=[];Y=arr(items)
 for j in range(5):
  n=m=0
  for h in group(items):
   p=[i for i in h if Y[i,j]==1];q=[i for i in h if Y[i,j]==0]
   if p and q:
    n+=1;m+=len(p)*len(q)
    C[p,j]=1/len(p);C[q,j]=-1/len(q)
  C[:,j]/=max(n,1);sizes.append((n,m))
 return C,sizes
def compare(items):
 Y=arr(items);E=[]
 for j in range(5):
  for h in group(items):
   p=[i for i in h if Y[i,j]==1];q=[i for i in h if Y[i,j]==0]
   for i in p:
    for k in q:E.append((i,k,j,1/(len(p)*len(q))))
 return np.array(E).T
def permutations(items,N,local=False,seed=309):
 rng=np.random.default_rng(seed);P=np.tile(np.arange(len(items)),(N+1,1))
 for h in group(items):
  for l in ([h[i:i+2] for i in range(0,len(h),2)] if local else [h]):
   P[1:,l]=np.array(l)[rng.random((N,len(l))).argsort(axis=1)]
 return P
def acc(scores,E,P):
 i,k,j,w=E;i=i.astype(int);k=k.astype(int);j=j.astype(int)
 dif=(scores[P[:,i],j]-scores[P[:,k],j]).round(10)
 vals=.5+.5*np.sign(dif)
 A=np.column_stack([np.average(vals[:,j==h],axis=1,weights=w[j==h]) if (j==h).any() else np.full(len(P),np.nan) for h in range(5)])
 return np.nanmean(A,axis=1),A,vals[0]
def pval(s):return np.mean(s>=s[0]-1e-10)
def scores(items):
 n=sum(v.q=='O' for v in items)
 assert all(v.q=="O" for v in items[:n]) and all(v.q=="S" for v in items[n:])
 C,tr=contrasts(items[:n]);te=items[n:];E=compare(te)
 feat=np.array([[len(v.txt)]+v.xy for v in items])
 feat=(feat-feat[:n].mean(0))/np.maximum(feat[:n].std(0),1e-12)
 V=textvec([v.txt for v in items])
 def predict(z):return (z[n:]@z[:n].T)@C
 return n,tr,E,{'text':predict(V),'geom':predict(feat),'right':np.tile(feat[n:,3:4],(1,5))}
def trial(tag,details=False,**kw):
 items=samples(**kw);n,tr,E,pred=scores(items);te=items[n:]
 print('\n'+tag,'train',n,'test',len(te),'rows and pairs training',tr,'test',contrasts(te)[1])
 P=permutations(te,9999);L=permutations(te,9999,True)
 records=[]
 for name,S in pred.items():
  T,A,V=acc(S,E,P);TL=acc(S,E,L)[0]
  print(name,'total %.5f p %.5f nearby p %.5f'%(T[0],pval(T),pval(TL)),'per trait',A[0].round(4),'null 95%',np.quantile(T[1:],[.025,.975]).round(4))
  for (i,k,j,w),v in zip(E.T,V):
   i,k,j=int(i),int(k),int(j)
   records.append([name,attrs[j],te[i].loc,te[i].txt,te[k].loc,te[k].txt,'%.6f'%S[i,j],'%.6f'%S[k,j],v])
 if details:
  with (B/'choices.tsv').open('w') as f:
   wr=csv.writer(f,delimiter='\t',lineterminator='\n')
   wr.writerow('model trait positive word1 negative word2 score1 score2 correct'.split());wr.writerows(records)
  for scan in sorted({v.scan for v in te}):
   l=samples(exclude=[scan]);nt,_,e,pr=scores(l)
   print('without',scan,sorted({v.grp[0] for v in te if v.scan==scan}),*[round(float(acc(s,e,permutations(l[nt:],0))[0][0]),4) for s in pr.values()])
if __name__=='__main__':
 summary()
 print('trait order',attrs)
 trial('ZL consensus',True)
 trial('IT consensus',book='IT')
 trial('A only',views='a')
 trial('B only',views='b')
 trial('panel',panel=True)
