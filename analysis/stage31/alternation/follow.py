from test import *
def MC(group,rows,seed=31073,n=4999):
 rng=np.random.default_rng(seed)
 x=np.tile(np.array([2*int(z[4])-1 for z in rows],np.int8),(n+1,1))
 for g in group.values():
  if len(g)>=2:
   g=np.array(g);cnt=int((x[0,g]>0).sum())
   if 0<cnt<len(g):x[1:,g]=2*(rng.random((n,len(g))).argsort(1)<cnt).astype(np.int8)-1
 return x
def test_subset(x,E,tag):
 if len(E)==0:print(tag,'none');return
 a,b=np.array(E).T
 v=(x[:,a]==x[:,b]).sum(1)
 delta=v[0]-v[1:].mean()
 print(tag,len(a),'vary',np.count_nonzero((x[:,a]!=x[0,a]).any(0)|(x[:,b]!=x[0,b]).any(0)),'obs',v[0],'expected',round(v[1:].mean(),2),'delta',round(delta,2),'sd',round(v[1:].std(),2),'upper',np.mean(v>=v[0]))
def predict(rows,edges,group,x,fn):
 # Pairing fixed by frame and order, inclusion conditional on a k/t pair.
 a,b=np.array(edges).T
 l,r=np.array([(u,v) for g in group.values() for u,v in zip(g[::2],g[1::2])]).T
 left=np.full(len(rows),-1);right=left.copy()
 left[b]=a;right[a]=b
 X=np.column_stack([x,np.zeros(len(x),dtype=np.int8)])
 votes=lambda s:X[:,left[s]]+X[:,right[s]]
 score=(votes(l)-votes(r))*(x[:,l]-x[:,r])
 trials=(x[:,l]!=x[:,r]).sum(1)
 hits=(score>0).sum(1);miss=(score<0).sum(1)
 z=.5+(hits-miss)/np.maximum(2*trials,1)
 print('prediction',len(l),'kept',trials[0],'wins',hits[0],'loss',miss[0],'ties',trials[0]-hits[0]-miss[0],'frac',round(z[0],4),'perm avg',round(z[1:].mean(),4),'upper',np.mean(z>=z[0]))
 with (D/(fn+'pred.tsv')).open('w') as f:
  print('quire','page','frame','row1','i1','form1','vote_t_minus_k_1','row2','i2','form2','vote_t_minus_k_2','score',sep='\t',file=f)
  for j,(u,v) in enumerate(zip(l,r)):
   if x[0,u]==x[0,v]:continue
   def entry(i):return (*rows[i][5:],int(X[0,left[i]])+int(X[0,right[i]]))
   print(rows[u][3],rows[u][0],rows[u][1],*entry(u),*entry(v),np.sign(score[0,j]),sep='\t',file=f)
def contrast(book,herb):
 rows,edges=sample(book,herb)
 para=defaultdict(int);block={}
 for r in read(book,True):
  if r.kind=='P0':
   if r.start:para[r.p]+=1
   block[r.name]=para[r.p]
 def diff(u,v):
  a,b=rows[u][1].split('*');c,d=rows[v][1].split('*')
  return a and b and c and d and a!=c and b!=d
 print(book,'H' if herb else 'non-H')
 hard=[e for e in edges if diff(*e)]
 for seg in ['page','para','line']:
  group=defaultdict(list)
  for j,(p,mask,first,q,t,s,i,w) in enumerate(rows):
   group[p,mask,0 if seg=='page' else (block[s] if seg=='para' else s)].append(j)
  x=MC(group,rows)
  test_subset(x,edges,seg)
  test_subset(x,hard,seg+'-hard')
  if seg=='page':
   predict(rows,edges,group,x,book+('_H_' if herb else '_nonH_'))
   for lag in (1,2,3):test_subset(x,[(u,v) for u,v in edges if rows[v][6]-rows[u][6]==lag],seg+str(lag))
def transfer(book,part):
 group=defaultdict(list);rows=[];E=[]
 # Label array from the independent list of zodiac rings, in transcription order.
 labels={r['label']:r['cc'] for r in tsv(D.parents[1]/'stage29/rings/targets.tsv')}
 prev=None;pos=defaultdict(int)
 for r in read(book,True):
  if part=='H' and not (r.kind=='P0' and r.ill=='H' and sheet(r.p) in skip):continue
  if part=='Cc' and r.kind!='Cc':continue
  if part=='Lz' and (r.name not in labels or r.kind!='Lz'):continue
  line=labels[r.name] if part=='Lz' else r.name
  for w in r.words:
   pos[line]+=1
   if w.count('k')+w.count('t')!=1 or re.search('p|f|c[kt]h',w):continue
   m=re.sub('[kt]','*',w);i=len(rows)
   if prev and prev[0]==line and pos[line]-prev[1]<=3 and prev[2]!=m:E.append((i-1,i))
   prev=(line,pos[line],m);group[r.p].append(i);rows.append((r.p,m,False,r.q,'t' in w))
 test_subset(MC(group,rows,n=9999),E,book+'-'+part+'-n'+str(len(rows)))
if __name__=='__main__':
 for book in FILES:
  for tag in ['H','Cc','Lz']:transfer(book,tag)
  for herb in (False,True):contrast(book,herb)
