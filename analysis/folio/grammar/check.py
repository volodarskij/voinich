from grammar import *
for book in FILES:
 rng=np.random.default_rng(16)
 pred=load(D/(book+'-predictions.tsv'))
 for task in ['word','ending']:
  g=defaultdict(list)
  for r in pred:
   if r['task']==task:g[r['id'].split('.')[0],r['stem']].append(r)
  hit=np.zeros(2000);n=0
  for a in g.values():
   if len(set(r['actual'] for r in a))<2:continue
   n+=len(a);ids={w:i for i,w in enumerate(sorted(set(r['actual'] for r in a)))}
   y=np.array([ids[r['actual']] for r in a]);p=np.array([ids.get(r['guess'],-1) for r in a])
   hit[0]+=sum(y==p)
   hit[1:]+=(rng.permuted(np.broadcast_to(y,(1999,len(y))),axis=1)==p).sum(1)
  print(book,task,n,hit[0]/n,hit[1:].mean()/n,np.mean(hit>=hit[0]))
 rows=[r for r in read(book) if r.kind=='P0']
 seq=list(triples(rows))
 forms=defaultdict(lambda:defaultdict(list));frames=defaultdict(lambda:defaultdict(set))
 for q,i,p,loc,l,w,h in seq:
  if i not in 'HSBP':continue
  forms[l,w,h][i].append(loc);frames[l,h][w].add(i)
 matches=[dict(text=' '.join(k),sections=''.join(sorted(v)),places=' '.join(sum(v.values(),[]))) for k,v in forms.items() if len(v)>1]
 print('shared triples',len(matches),Counter(len(r['sections']) for r in matches))
 write(D/(book+'-shared.tsv'),sorted(matches,key=lambda r:-len(r['sections'])))
 groups=defaultdict(list)
 for q,i,p,loc,l,w,h in seq:
  if i in 'HSBP':groups[i,p].append((w,h))
 res=[]
 for sec in 'HSBP':
  for end in ['y','n','r','l','s','o']:
   for head in ['q','ch','sh','o','a','d']:
    n=hits=expected=0
    for (i,p),a in groups.items():
     if i!=sec:continue
     k=sum(w.endswith(end) for w,h in a);n+=k
     hits+=sum(w.endswith(end) and h.startswith(head) for w,h in a)
     expected+=k*sum(h.startswith(head) for w,h in a)/len(a)
    res.append(dict(section=sec,end=end,head=head,n=n,hits=hits,expected=expected,ratio=hits/max(expected,1e-8)))
 write(D/(book+'-edges.tsv'),res)
 for e,h in [('y','q'),('n','ch'),('r','a'),('l','o')]:
  print(e,h,[(r['section'],r['hits'],round(r['expected'],1))for r in res if r['end']==e and r['head']==h])
