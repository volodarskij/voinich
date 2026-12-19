from pathlib import Path
import numpy as np,sys
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
A=D.parents[1];T=A/'stage38/theme'
sys.path.insert(0,str(A/'stage39'))
from source import read,write,load,FILES
N=999
def run(book):
 rows=load(D.parent/('origin/'+book+'-residual.tsv'))
 base={r.name:r for r in read(book) if r.kind=='P0'}
 freq=Counter(r['word'] for r in rows)
 vocab={t:i for i,t in enumerate(sorted(freq))}
 pages=list(dict.fromkeys(r['page'] for r in rows));L=len(pages)
 pi={p:i for i,p in enumerate(pages)}
 q=np.array([next(r['q'] for r in rows if r['page']==p) for p in pages])
 sec=np.array([next(r.ill for r in base.values() if r.p==p) for p in pages])
 bypage=defaultdict(list);strata=defaultdict(list);seq=[]
 for i,r in enumerate(rows):
  name,j=r['id'].split('.w');j=int(j)-1;line=base[name]
  assert line.words[j]==r['word']
  if not j or line.cuts[j-1]!='.' or not line.words[j-1]:seq.append([])
  seq[-1].append(i)
  p=r['page'];bypage[p].append(i)
  strata[p,len(r['word']),freq[r['word']].bit_length()].append(i)
  r['section']=line.ill;r['freq']=freq[r['word']]
  r['unexpected']=float(r['complete'])-float(r['general'])
 P=np.array([pi[r['page']] for r in rows]);V=np.array([vocab[r['word']] for r in rows])
 # Only pairs of distinct pages sharing a word can contribute to a scalar product.
 pairs=np.unique(P+L*V);groups=defaultdict(list)
 for i,a in enumerate(pairs):groups[a//L].append(i)
 left,right=np.array([(i,j) for g in groups.values() for k,i in enumerate(g) for j in g[:k]]).T
 bins=(pairs[left]%L)*L+pairs[right]%L
 inv=np.searchsorted(pairs,P+L*V)
 same=q[:,None]==q
 topic=np.zeros((L,L))
 for a in 'HPS':
  for b in 'HPS':
   mask=(sec[:,None]==a)&(sec==b)&~same
   topic[mask]=(1/3 if a==b else -1/6)/mask.sum()
 anns=[{r['id']:r for r in load(T/c/'labels.tsv')} for c in ('observer','second')]
 images={}
 for attr in ['heads','blue','red','sides','root']:
  g=defaultdict(list);y=np.zeros(L);comp=[]
  for r in load(T/'list.tsv'):
   a,b=[d[r['id']][attr] for d in anns]
   if a==b and a.isdigit():
    i=pi[r['p']];y[i]=int(a);g[r['sheet']].append(i)
  weights=np.zeros(L)
  for ids in g.values():
   if np.ptp(y[ids])==0:continue
   weights[ids]=(y[ids]-y[ids].mean())/len(ids)
   z=[(i,j) for i in ids for j in ids if y[i]>y[j]]
   comp.extend((i,j,1/len(z)) for i,j in z)
  i,j,w=map(np.array,zip(*comp));images[attr]=(weights,i,j,w/w.sum())
 pos=np.arange(len(rows));segment=np.empty(len(rows),int)
 for z,ids in enumerate(seq):segment[ids]=z
 Q=np.unique(q,return_inverse=True)[1][P]
 def metrics(sel,examples=False):
  seen=np.bincount(inv[sel],minlength=len(pairs))>0
  norm=np.sqrt(np.maximum(1,np.bincount(pairs[seen]%L,minlength=L)))
  K=np.bincount(bins[seen[left]&seen[right]],minlength=L*L).reshape(L,L)
  K=(K+K.T)/np.outer(norm,norm)
  scores={'section':(K*topic).sum()}
  K[same]=0
  for attr,(weights,i,j,w) in images.items():
   pred=(K*weights).sum(1);diff=pred[i]-pred[j]
   scores[attr]=w@((diff>1e-10)+.5*(abs(diff)<=1e-10))
  ids=pos[sel];n=len(vocab)
  reps=[]
  for k,key in [(2,'pair'),(3,'triple'),(2,'adjacent')]:
   good=segment[ids[k-1:]]==segment[ids[:1-k]]
   if key=='adjacent':good&=np.diff(ids)==1
   starts=np.flatnonzero(good)
   enc=np.zeros(len(starts),np.int64)
   for j in range(k):enc=n*enc+V[ids[starts+j]]
   keyq=np.unique(enc*32+Q[ids[starts]])//32
   hits=keyq[1:][keyq[1:]==keyq[:-1]]
   scores[key]=len(np.unique(hits))
   if examples:
    for s in starts[np.isin(enc,hits)]:
     a=[rows[t] for t in ids[s:s+k]]
     reps.append(dict(type=key,text=' '.join(r['word'] for r in a),q=a[0]['q'],id=' '.join(r['id'] for r in a)))
  return scores,reps
 out=[];summary=[]
 for mode in ['complete','unexpected']:
  sel=np.zeros(len(rows),bool)
  for g in bypage.values():sel[sorted(g,key=lambda i:-float(rows[i][mode]))[:(len(g)+4)//5]]=1
  for i,r in enumerate(rows):r['keep_'+mode]=int(sel[i])
  obs,reps=metrics(sel,True)
  if reps:write(D/(book+'-'+mode+'-phrases.tsv'),reps)
  print(book,mode,sum(sel),len(set(V[sel])),sum(rows[i]['freq']==1 for i in pos[sel]),obs,flush=True)
  for matched,blocks in [(True,strata),(False,bypage)]:
   rng=np.random.default_rng(42);scores=[]
   Y=np.tile(sel,(N,1));mov=0
   for g in blocks.values():
    if sel[g].any() and not sel[g].all():
     Y[:,g]=rng.permuted(Y[:,g],axis=1);mov+=sum(sel[g])
   for mask in Y:scores.append(list(metrics(mask)[0].values()))
   for (name,v),null in zip(obs.items(),np.array(scores).T):
    p=(1+sum(null>=v-1e-10))/(N+1)
    out.append(dict(mode=mode,control='matched' if matched else 'page',metric=name,n=sum(sel),movable=mov,observed=v,expected=null.mean(),p=p,p18=min(1,18*p)))
 write(D/(book+'-tests.tsv'),out);write(D/(book+'-tokens.tsv'),rows)
for b in FILES:run(b)
