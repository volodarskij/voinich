from mask_network import *
from random import Random
def build(ed):
 graph=defaultdict(lambda:defaultdict(list));obs=defaultdict(list)
 for r in read(ed):
  if r.kind!='P0':continue
  p=r.q,r.p;prev=prev2=''
  for i,t in enumerate(r.words+['']):
   if not t or i and r.cuts[i-1]!='.':
    if prev:graph[p][prev].append('')
    prev=prev2=''
   if t:
    graph[p][prev].append(t)
    if prev2:obs[p].append((prev2,prev,t))
    prev2,prev=prev,t
 return graph,obs
def trial(ed,rep=500):
 rng=Random(153)
 graphs,obs=build(ed)
 totals=np.zeros((2,rep+1,4),int)
 for (q,p),g in graphs.items():
  ends={t:cls(t)[1] for t in g if t}
  choices=[t for t in g if t and len(g[t])>1]
  def score(tri):
   a=b=c=d=0
   for x,m,y in tri:
    if x==m or y==m:continue
    a+=1
    if x==y:b+=1
    elif ends[x]==ends[y]:
     c+=1;d+=m=='daiin'
   return a,b,c,d
  arr=totals[int(q in ('M','T'))]
  arr[0]+=score(obs[q,p])
  if not choices:
   arr[1:]+=score(obs[q,p]);continue
  for h in range(1,rep+1):
   # choose independent last edges; resample any directed cycle until rooted
   last={t:rng.randrange(len(g[t])) for t in choices}
   done={''}
   for t in g:
    while t not in done:
     path={};v=t
     while v not in done and v not in path:
      path[v]=len(path);v=g[v][last.get(v,0)]
     if v in done:done.update(path);break
     for u,k in path.items():
      if k>=path[v] and u in last:last[u]=rng.randrange(len(g[u]))
   stack={t:vs.copy() for t,vs in g.items()}
   for t,j in last.items():
    u=stack[t];u[0],u[j]=u[j],u[0]
    for k in range(len(u)-1,1,-1):
     z=rng.randint(1,k);u[k],u[z]=u[z],u[k]
   rng.shuffle(stack[''])
   a=b='';tri=[]
   while stack[b]:
    c=stack[b].pop()
    if a and b and c:tri.append((a,b,c))
    a,b=b,c
   assert not any(stack.values())
   arr[h]+=score(tri)
 for j,z in enumerate(totals):
  print(ed,j,z[0],z[1:].mean(0).round(2),(z>=z[0]).mean(0).round(4))
if __name__=='__main__':
 for ed in ['ZL','IT']:trial(ed)
