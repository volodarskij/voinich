from iv import *
from collections import Counter,defaultdict
from types import SimpleNamespace as NS
import numpy as np,random,csv,math
def corpus(book='ZL',join=True):
 rows=read(book,join);L=[];P=Counter();pairs=Counter();lines=[]
 for r in rows:
  if r.kind.startswith('P'):
   P.update(w for w in r.words if w)
   seq=[]
   for j,w in enumerate(r.words):
    if not w or (j and r.cuts[j-1]!='.'):
     if seq: lines.append((r.name,''.join(seq)))
     seq=[]
    if w:
     if seq:pairs[seq[-1]+w]+=1
     seq.append(w)
   if seq: lines.append((r.name,''.join(seq)))
  if r.kind.startswith('L') and r.words and all(r.words):
   s=''.join(r.words);L.append(NS(w=s,k=r.kind,p=r.p,q=r.q,name=r.name,n=len(s),tokens=len(r.words)))
 return rows,L,P,pairs,lines
def summary(book):
 rows,L,P,pairs,lines=corpus(book)
 print(book,'P tokens/types',sum(P.values()),len(P),'L loci',len(L))
 cnt=Counter()
 for r in L:
  r.hit=int(r.w in P);r.adj=int(r.w in pairs)
  r.loc=[(name,w.count(r.w)) for name,w in lines if r.w in w]
  r.any=int(bool(r.loc));r.cnt=sum(n for _,n in r.loc)
 print('class n mean_len word word_or_join2 substr initial_o')
 for k in sorted({r.k for r in L}):
  z=[r for r in L if r.k==k]
  print(k,len(z),round(np.mean([r.n for r in z]),2),sum(r.hit for r in z),sum(r.hit or r.adj for r in z),sum(r.any for r in z),sum(r.w.startswith('o') for r in z))
 for q in ['O','S']:
  for k in ['Lc','Lf']:
   z=[r for r in L if r.k==k and r.q==q]
   print(q,k,len(z),sum(r.hit for r in z),sum(r.hit or r.adj for r in z),sum(r.any for r in z))
 with (B/f'coverage_{book}.tsv').open('w') as f:
  print('locus','kind','Q','string','words_L','in_P','two_P','in_line','first_line',sep='\t',file=f)
  for r in L:print(r.name,r.k,r.q,r.w,r.tokens,P[r.w],pairs[r.w],r.cnt,r.loc[0][0] if r.loc else '-',sep='\t',file=f)
 types={r.name:r.kind for r in rows}
 with (B/'annot_a.tsv').open() as f:
  a={d['locus']:d['row'] for d in csv.DictReader(f,delimiter='\t')}
 first=set();seen=set()
 for l,row in a.items():
  tag=(l.split('.')[0],row)
  if types.get(l)=='Lf' and tag not in seen:first.add(l);seen.add(tag)
 for mode in ['panel','panel+o','first','first+o']:
  match=[]
  for c in L:
   if c.k!='Lc':continue
   choices=[r for r in L if r.k=='Lf' and r.p==c.p and r.n==c.n and
     (not mode.endswith('+o') or (r.w[0]=='o')==(c.w[0]=='o')) and (not mode.startswith('first') or r.name in first)]
   if choices:match.append((c,choices))
  print('same length',mode,len(match),'jars','over',len(set(c.p for c,u in match)),'panels')
  if match:
   print('  jar, Lf average per jar',[(attr,round(np.mean([getattr(c,attr) for c,u in match]),3),round(np.mean([np.mean([getattr(r,attr) for r in u]) for c,u in match]),3)) for attr in ['hit','any']])
 print()
def permute(book='ZL',join=True,Lmin=5,t=2,N=9999):
 _,L,P,pairs,lines=corpus(book,join);R=[r for r in L if len(r.w)>=Lmin]
 orig=[r.w for r in R];chg=[0]*len(R);sim=np.zeros((N+1,len(R)),dtype=np.int8)
 sim[0]=[w in P for w in orig];rand=random.Random(644);groups=defaultdict(list)
 for i,r in enumerate(R):groups[(r.k,r.n)].append(i)
 cuts=[(i,ids) for (k,n),ids in groups.items() if len(ids)>1 for i in range(t+1,n)]
 for it in range(1,N+1):
  x=orig.copy()
  for i,ids in cuts:
   g=defaultdict(list)
   for j in ids:g[x[j][i-t:i]].append(j)
   for idx in g.values():
    if len(idx)==1:continue
    tails=[x[j][i:] for j in idx];rand.shuffle(tails)
    for j,v in zip(idx,tails):x[j]=x[j][:i]+v
  if it==1:
   for (_,n),ids in groups.items():
    for j in range(n-t):
     assert Counter(x[i][j:j+t+1] for i in ids)==Counter(orig[i][j:j+t+1] for i in ids)
  sim[it]=[w in P for w in x]
  for j,w in enumerate(x):chg[j]+=(w!=orig[j])
 def info(label,sel):
  idx=[i for i,r in enumerate(R) if sel(r)]
  s=sim[:,idx].sum(axis=1)
  p=min(1,2*min(np.mean(s<=s[0]),np.mean(s>=s[0])))
  print(f'{label:10} n={len(idx):3} mutable={sum(chg[j]>0 for j in idx):3} mean_changed={sum(chg[j] for j in idx)/N:6.1f} hits={s[0]:3} sim={np.mean(s[1:]):6.2f} sd={np.std(s[1:]):5.2f} p2={p:.4f}')
 print('full',book,'join',join,'min',Lmin,'matching',t)
 info('all',lambda r:True)
 for k in ['Lc','Lf','Lz','L0','Ln','Lt','Ls']:
  info(k,lambda r:r.k==k)
  info('no '+k,lambda r:r.k!=k)
 for state in [True,False]:info('o' if state else 'non-o',lambda r:(r.w[0]=='o')==state)
 with (B/f'tails_{book}_{t}.tsv').open('w') as f:
  print('locus','kind','w','hits','change_share','p_hits',sep='\t',file=f)
  for i,r in enumerate(R):
   print(r.name,r.k,r.w,int(sim[0,i]),round(chg[i]/N,4),round(float(sim[1:,i].mean()),4),sep='\t',file=f)
if __name__=='__main__':
 for book in ['ZL','IT']:summary(book)
 for book in ['ZL','IT']:permute(book)
