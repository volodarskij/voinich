from mask_network import *
for ed in ['ZL','IT']:
 d=load(D/(ed+'_transition.tsv'))
 print(ed)
 for group in [d,[r for r in d if r['word'] not in [r['left'],r['right']]]]:
  print(len(group),[sum(r[k]==r['word'] for r in group) for k in ['leaf','near','far','no_leaf']])
  gains=Counter()
  for r in group:gains[r['q']]+=int(r['near']==r['word'])-int(r['leaf']==r['word'])
  print(sorted(gains.items()))
 print(Counter(r['word'] for r in d if r['near']==r['word']).most_common(10))
 def graph(part):
  a=defaultdict(list)
  for r in d:
   if (r['q'] in ('M','T'))==part:a[r['p']].append((cls(r['left']),cls(r['word'])))
  out=defaultdict(lambda:np.zeros(3))
  for v in a.values():
   n=len(v)
   for i in [0,1]:
    for j in [0,1]:
     x=Counter(l[i] for l,t in v);y=Counter(t[j] for l,t in v);c=Counter((l[i],t[j]) for l,t in v)
     for l,u in x.items():
      for t,w in y.items():
       out[i,l,j,t]+=np.array([c[l,t],u*w/n,u*w*(n-u)*(n-w)/(n*n*max(n-1,1))])
  return out
 a,b=graph(True),graph(False)
 z=sorted([((v[0]-v[1])/np.sqrt(v[2]),k) for k,v in a.items() if v[1]>=20 and v[2]>0],reverse=True)
 table=[dict(left_end=k[0],left=k[1],target_end=k[2],target=k[3],MT=int(a[k][0]),expected=round(a[k][1],2),outside=int(b[k][0]),expected_out=round(b[k][1],2)) for _,k in z]
 write(D/(ed+'_edges.tsv'),table)
 print(table[:4])
