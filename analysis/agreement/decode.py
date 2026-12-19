from tokens import *
from functools import lru_cache
from heapq import nsmallest
from math import log
tr,_=data(2,True);freq=Counter(w for w,*_ in tr)
V=sorted(freq);index={w:i for i,w in enumerate(V)}
models=dict(np.load(P/'matrix.npz'))
def cases(n):
 for i in np.where(split==2)[0]:
  for j in range(1,len(S[i])-n):
   a=S[i][j-1:j+n+1]
   if all(a):yield i,j,a[0],tuple(a[1:-1]),a[-1]
def best(paths):
 return nsmallest(5,paths,key=lambda t:(-round(t[0],11),t[1]))
def decoder(A,allowed):
 # For paths sharing an endpoint, only the best five can enter global top five.
 M=np.log(A)
 @lru_cache(None)
 def edges(symbol):
  groups=defaultdict(list)
  for k in allowed(symbol):groups[V[k][0],V[k][-1]].append((log(freq[V[k]]),(k,)))
  return [(x,y,best(v)) for (x,y),v in groups.items()]
 @lru_cache(None)
 def step(left,tokens):
  if not tokens:return {left:[(0.,())]}
  old=step(left,tokens[:-1]);incoming={};new=defaultdict(list)
  for x,y,opts in edges(tokens[-1]):
   if x not in incoming:
    incoming[x]=best((s+M[u,x],path) for u,L in old.items() for s,path in L)
   new[y].extend((s+v,path+w) for s,path in incoming[x] for v,w in opts)
  return {u:best(v) for u,v in new.items()}
 def predict(left,tokens,right):
  return [r for s,r in best((s+M[u,right],path) for u,L in step(left,tokens).items() for s,path in L)]
 return predict
def options(size):return [i for i,w in enumerate(V) if size==0 or len(w)==size]
def render(ws):return ' '.join(map(show,ws))
def validate():
 from itertools import product
 for k,M in models.items():
  fn=decoder(M,lambda s:range(14))
  for n in range(1,4):
   for x,z in [(2,5),(32,18)]:
    def val(path):
     s=0;h=x
     for j in path:
      w=V[j];s+=log(freq[w])+log(M[h,w[0]]);h=w[-1]
     return s+log(M[h,z])
    assert fn(x,(0,)*n,z)==[p for _,p in best((val(p),p) for p in product(range(14),repeat=n))]
def evaluate():
 stats=[];detail=[];pairs=[]
 funcs={k:decoder(A,options) for k,A in models.items()}
 for n in [1,2,3]:
  rows=list(cases(n));truth=[tuple(index.get(w,-1) for w in a) for _,_,_,a,_ in rows]
  for h in [0,1]:
   for key,fn in funcs.items():
    hits=[]
    for (i,j,l,a,r),target in zip(rows,truth):
     candidates=fn(l[-1],tuple(len(w)*h for w in a),r[0])
     pred=candidates[0] if candidates else (-2,)*n
     hits.append([int(pred==target),int(target in candidates),sum(x==y for x,y in zip(pred,target)),int(min(target)>=0)])
     detail.append([n,h,key,names[i],j+1,show(l),render(a),show(r),*hits[-1],*[render([V[id] for id in seq]) for seq in candidates],*['']*(5-len(candidates))])
    first,top,correct,covered=np.sum(hits,axis=0);N=len(rows)
    stats.append([n,h,key,N,covered,first,first/N,top,top/N,correct,correct/(n*N)])
    print(*stats[-1],flush=True)
 save('chains','hidden lengthKnown model n covered exact accuracy top5 top5Rate words wordAccuracy',stats)
 save('predictions','hidden lengthKnown model line start left actual right exact top5 words covered best alt2 alt3 alt4 alt5',detail)
if __name__=='__main__':validate();evaluate()
