from forward import *
for ed in ['ZL','IT']:
 d=load(D/(ed+'_forward.tsv'));z=dict(np.load(D/(ed+'_forward.npz')))
 index=defaultdict(list);counts=defaultdict(Counter)
 lines=[r for r in read(ed) if r.kind=='P0']
 for i,r in enumerate(d):index[r['line']].append(i)
 for r in lines:
  for w in r.words:
   if w:counts[r.q][w]+=1
 hist=defaultdict(Counter);cache={};out=[]
 for r in lines:
  if r.q not in cache:
   c=sum([v for q,v in counts.items() if q!=r.q],Counter())
   keys=defaultdict(list)
   for w in c:keys[label(w)].append(w)
   cache[r.q]=[(sum(c[w] for w in keys[j]),max(keys[j],key=c.get),c) for j in range(len(labels))]
  h=hist[r.p]
  if index[r.name]:
   totals=np.zeros(len(labels));best=[];values=[]
   for n,w,c in cache[r.q]:
    best.append(w);values.append(30*c[w]/n)
   for w,num in h.items():
    j=label(w);n,_,c=cache[r.q][j];totals[j]+=num
    value=num+30*c[w]/n
    if value>values[j]:values[j]=value;best[j]=w
   prob=np.array(values)/(totals+30)
   for i in index[r.name]:
    t=d[i];assert t['w']==r.words[int(t['i'])]
    out.append(dict(line=r.name,i=t['i'],w=t['w'],clean=t['clean'],**{k:best[(v[i]*prob).argmax()] for k,v in z.items()}))
  h.update(w for w in r.words if w)
 assert len(out)==len(d)
 write(D/(ed+'_forward_word.tsv'),out)
 for flag in [False,True]:
  a=[r for r in out if not flag or int(r['clean'])]
  print(ed,flag,len(a),{k:sum(r[k]==r['w'] for r in a) for k in z})
 rng=np.random.default_rng(42)
 for left,right in [('last','local'),('control','both'),('last','both')]:
  for flag in [False,True]:
   by=defaultdict(lambda:np.zeros(2))
   for r in d:
    if flag and not int(r['clean']):continue
    by[re.match('f[0-9]+',r['p'])[0]]+=[float(r[left+'_loss'])-float(r[right+'_loss']),1]
   a=np.array(list(by.values()));sim=rng.multinomial(len(a),np.ones(len(a))/len(a),size=5000)@a
   print(left,right,flag,np.quantile(sim[:,0]/sim[:,1],[.025,.5,.975]).round(5),sum(a[:,0]>0),len(a))
