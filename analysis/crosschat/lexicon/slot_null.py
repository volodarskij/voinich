from frame_chain import *
for ed in ['ZL','IT']:
 pairs=[(r['u'],r['v']) for r in load(D/'ZL_frame_slots.tsv')[:10]]
 words=set(sum(([a,b] for a,b in pairs),[]))
 rng=Random(469)
 _,obs=build(ed);g=defaultdict(list)
 for (q,p),rows in obs.items():
  for a,w,b in rows:
   if w in words and w not in (a,b):g[p,w].append((a,b))
 blocks=[(p,w,list(zip(*v))[0],list(list(zip(*v))[1])) for (p,w),v in g.items()]
 arr=[]
 for i in range(1001):
  d=defaultdict(lambda:defaultdict(set))
  for p,w,x,y in blocks:
   if i:rng.shuffle(y)
   for a,b in zip(x,y):d[w][a,b].add(p)
  arr.append([sum(len(d[u][k]|d[v][k])>=2 for k in d[u].keys() & d[v].keys()) for u,v in pairs])
 z=np.array(arr)
 for pair,x,m,t in zip(pairs,z[0],z[1:].mean(0),(z>=z[0]).mean(0)):print(ed,*pair,x,round(float(m),2),round(float(t),3))
