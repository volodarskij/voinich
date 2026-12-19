import numpy as np,json,itertools as it,collections as co
abc,D=json.load(open('lines.json'))
M=np.load('model.npz');pi,A,B=[M[k] for k in ('pi','A','B')]
rng=np.random.default_rng(113114);N=4999
def test(x,y):return (1+np.sum(y>=x-1e-10))/(len(y)+1)
def score(p,xs):
 b=h=n=0
 for x in xs:
  if x>1:
   q=(B@p[...,None])[:,:,0].mean(0)[2:]
   b-=np.log2(q[x-2]/q.sum());h+=q.argmax()==x-2;n+=1
  u=p*B[:,x];p=np.einsum('ij,ijk->ik',u/u.sum(1,keepdims=True),A)
 return p,np.array([b,h,n])
def path(s):
 n=len(s);a=np.arange(1<<n);bits=1<<np.arange(n)
 dp=np.full((len(a),n),-np.inf);prev=np.zeros_like(dp,dtype=int)
 dp[bits,np.arange(n)]=0
 size=np.array([int(i).bit_count() for i in a])
 for k in range(2,n+1):
  for j,b in enumerate(bits):
   I=a[(size==k)&((a&b)>0)]
   v=dp[I-b]+s[j];dp[I,j]=v.max(1);prev[I,j]=v.argmax(1)
 mask=int(a[-1]);j=dp[-1].argmax();out=[]
 while mask:
  out.append(j);j,mask=prev[mask,j],mask^bits[j]
 return np.array(out)
assert abs(np.diff(path(-abs(np.subtract.outer(np.arange(6),np.arange(6)))))).sum()==5
keys=sorted(D,key=lambda k:(k.split('.')[0],int(k.split('.')[1])))
for mode in ['star','near']:
 R=[];tot=np.zeros((3,3));first=[];groups=[]
 for k in keys:
  l=D[k];x=l['x'];new=k.endswith('.1');start=l[mode]>=0
  if new:groups.append([]);assert start
  if start:
   groups[-1].append(len(R));R.append(dict(id=k,fill=l[mode],lines=[],words=[],seq=[],e=[],extra=False))
  r=R[-1];r['lines'].append(k);r['extra']|=l['extra']
  for w,g in it.groupby(zip(l['w'],x),lambda z:z[0]):
   word=''.join(abc[z] for _,z in g);r['words'].append(word)
  r['seq']+=x;r['e']+=[l['e'].get(str(i)) for i in range(len(x))]
  p,v=score(pi if new else p,x);q,u=score(pi if start else q,x);z,t=score(pi,x)
  tot+=np.array([v,u,t])
  if not new:
   c=score(old,x[:8])[1];b=score(pi,x[:8])[1]
   if c[2]:first.append((k.split('.')[0],start,(c[0]-b[0])/c[2],len(R)-1,k))
  old=z
 print(mode,tot[:,2],tot[:,:2]/tot[:,2:])
 G=[np.array(g) for g in groups];assert len(R)==56
 ids=[r['id'] for r in R]
 def features(r,n):
  x=np.array(r['seq']);a=x if n==1 else x[:-1]*33+x[1:]
  a=a[x>1] if n==1 else a[(x[:-1]>1)&(x[1:]>1)]
  h=np.bincount(a,minlength=33**n);return np.sqrt(h/h.sum())
 F=np.array([np.r_[features(r,1),features(r,2)] for r in R])/np.sqrt(2)
 S=F@F.T
 def phase(e):
  i=np.array([j for j,v in enumerate(e) if v!=None]);v=np.array([e[j] for j in i])
  return (v-v.mean())@np.exp(2j*np.pi*i/6)
 Z=np.array([phase(r['e']) for r in R])
 for clean in (False,True):
  keep=[i for g in G for i in (g[:-1] if clean else g) if not clean or not R[i]['extra']]
  z=Z[keep];obs=abs(z.sum());null=abs(np.exp(2j*np.pi*rng.integers(6,size=(N,len(z)))/6)@z)
  print('phase',len(z),round(obs,2),test(obs,null))
  gains=0;sim=np.zeros(N)
  for g in G:
   a,b=zip(*[(s,v) for _,s,v,i,k in first if i in g and i in keep and (not clean or not D[keys[keys.index(k)-1]]['extra'])])
   a=np.array(a);b=np.array(b);n=a.sum()
   gains+=b[a].mean()-b[~a].mean()
   y=b[rng.random((N,len(a))).argsort(1)]
   sim+=y[:,:n].mean(1)-y[:,n:].mean(1)
  print('reset delta',gains/4,test(gains,sim))
 parity=np.concatenate([(-1)**np.arange(len(g)) for g in G])
 fill=np.array([1-2*r['fill'] for r in R])
 print('alternation',[(fill[g]*parity[g]).tolist()[0] if np.ptp(fill[g]*parity[g])==0 else None for g in G])
 for var in (parity,fill):
  diff=np.array([F[g[var[g]>0]].mean(0)-F[g[var[g]<0]].mean(0) for g in G])
  print('contrast',(17*test(np.linalg.norm(diff.sum(0)),np.linalg.norm(np.array(list(it.product([-1,1],repeat=4)))@diff,axis=1))-1)/16)
 adj=np.zeros(N+1);hits=adj.copy();paths=[]
 for g in G:
  a=g[rng.permutation(len(g))];order=a[path(S[np.ix_(a,a)])];paths.append([ids[i] for i in order])
  rank=np.zeros(56,int);rank[order]=np.arange(len(g))
  perms=np.vstack([g,g[rng.random((N,len(g))).argsort(1)]])
  adj+=S[perms[:,:-1],perms[:,1:]].sum(1)
  hits+=(abs(np.diff(rank[perms]))==1).sum(1)
  print(ids[g[0]],sum(abs(np.diff(order))==1))
 for v in [adj/52,hits]:print(v[0],v[1:].mean(),test(v[0],v[1:]))
 print('gain star, other',*[np.mean([v for _,s,v,i,k in first if s==t]) for t in (True,False)])
 length=np.log([len(r['seq']) for r in R])
 ii,jj=np.triu_indices(56,1)
 mask=np.array([ids[i][:5]==ids[j][:5] for i,j in zip(ii,jj)])
 i,j=ii[mask],jj[mask]
 H=np.column_stack([length[i]+length[j],abs(length[i]-length[j]),length[i]*length[j],*[np.isin(i,g) for g in G]])
 T=np.zeros_like(S);T[i,j]=S[i,j]-H@np.linalg.lstsq(H,S[i,j],rcond=None)[0];T+=T.T
 v=np.zeros(N+1)
 for g in G:
  o=np.vstack([g,g[rng.random((N,len(g))).argsort(1)]])
  v+=T[o[:,:-1],o[:,1:]].sum(1)
 print('length adjusted',v[0]/52,test(v[0],v[1:]))
 if mode=='near':continue
 json.dump(paths,open('paths.json','w'))
 np.savetxt('matrix.tsv',S,delimiter='\t',fmt='%.6f',header='\t'.join(ids),comments='')
 words=[r['words'] for r in R]
 def pairs(ws):
  return co.Counter((x,y) for w in ws for x,y in set(zip(w,w[1:])) if '?' not in x+y)
 def count(c):return sum(n*(n-1)//2 for n in c.values())
 c=pairs(words);null=np.array([count(pairs([rng.permutation(w).tolist() for w in words])) for _ in range(999)])
 print('pairs',count(c),null.mean(),test(count(c),null),c.most_common(3))
 i,j=np.unravel_index(np.triu(S,1).argmax(),S.shape);print(ids[i],ids[j],S[i,j])
 json.dump(R,open('records.json','w'))
R=json.load(open('records.json'))
import random
random.seed(114)
def lines(r):
 for k in r['lines']:
  l=D[k];yield [''.join(abc[x] for _,x in g) for _,g in it.groupby(zip(l['w'],l['x']),lambda z:z[0])]
L=[list(lines(r)) for r in R]
def within(shuffle):
 c=co.Counter()
 for ls in L:
  ps=set()
  for w in ls:
   if shuffle:w=random.sample(w,len(w))
   ps.update((x,y) for x,y in zip(w,w[1:]) if '?' not in x+y)
  c.update(ps)
 return count(c)
obs=within(False);null=np.array([within(True) for _ in range(999)])
print('within',obs,null.mean(),test(obs,null))
with open('map.html','w') as out:
 out.write("""<!doctype html><meta charset=utf-8><title>56 записей</title>
<style>body{background:#102132;color:#efefde;font:16px system-ui;margin:4vw}main{display:flex;flex-wrap:wrap;gap:28px}canvas{width:min(560px,90vw);cursor:crosshair}article{max-width:490px;line-height:1.6}pre{white-space:pre-wrap;color:#97e4d0}</style>
<h1>56 записей · f113r — f114v</h1><p>Оси идут в порядке рукописи. Линии разделяют стороны. Светлее означает больше сходства. Выберите клетку.</p>
<main><canvas width=560 height=560></canvas><article></article></main><script>const R="""+json.dumps([[r['id'],r['fill'],[' '.join(w) for w in ls]] for r,ls in zip(R,L)])+',S='+json.dumps(np.loadtxt('matrix.tsv',skiprows=1).tolist())+""";
const c=document.querySelector('canvas'),ctx=c.getContext('2d');
function draw(a,b){
 S.forEach((row,i)=>row.forEach((v,j)=>{ctx.fillStyle=i==j?'#101924':'hsl(168,48%,'+Math.max(8,Math.min(92,42+330*(v-.84)))+'%)';ctx.fillRect(j*10,i*10,10,10)}));
 ctx.fillStyle='#102132';for(let i of [160,310,440]){ctx.fillRect(i,0,2,560);ctx.fillRect(0,i,560,2)}
 ctx.strokeStyle='#ffb345';ctx.lineWidth=2;ctx.strokeRect(b*10,a*10,10,10);
 document.querySelector('article').innerHTML='<b>Сходство '+S[a][b].toFixed(4)+'</b>'+[a,b].map(i=>'<h3>'+(R[i][1]?'★':'☆')+' '+R[i][0]+'</h3><pre>'+R[i][2].join('\\n')+'</pre>').join('')+'Знак ? обозначает ненадёжное чтение.'}
c.onclick=e=>draw(Math.min(55,Math.floor(e.offsetY*56/c.clientHeight)),Math.min(55,Math.floor(e.offsetX*56/c.clientWidth)));draw(1,15)</script>""")
