from forward import *
@lru_cache(None)
def ops(a,b):
 if not one(a,b):return []
 u,v=(1,1) if len(a)==len(b) else (int(len(a)>len(b)),int(len(b)>len(a)))
 return [(a[i:i+u],b[i:i+v],0 if i==0 else 2 if i+u==len(a) else 1) for i in range(len(a)-u+1) if a[:i]+b[i:i+v]+a[i+u:]==b]
def run_copy(ed):
 d=build(ed);zz=np.load(D/(ed+'_forward.npz'))['last']
 counts=defaultdict(Counter);rules=defaultdict(Counter)
 for r in read(ed):
  if r.kind=='P0':counts[r.q].update(w for w in r.words if w)
 for q,p,line,i,start,w,a,prev,h in d:
  for s in a:
   variants=ops(s,w)
   for op in variants:rules[q][op]+=1/len(variants)
 lines=defaultdict(list)
 for i,r in enumerate(d):lines[r[2]].append(i)
 cache={};history=defaultdict(Counter);out=[]
 for r in read(ed):
  if r.kind!='P0':continue
  if r.q not in cache:
   c=sum([v for q,v in counts.items() if q!=r.q],Counter())
   op=sum([v for q,v in rules.items() if q!=r.q],Counter())
   by=defaultdict(list)
   for w in c:by[label(w)].append(w)
   cache[r.q]=c,op,[sum(c[w] for w in by[j]) for j in range(len(labels))],[max(by[j],key=c.get) for j in range(len(labels))]
  c,op,tot,top=cache[r.q];hist=history[r.p];pc=Counter()
  for w,n in hist.items():pc[label(w)]+=n
  for i in lines[r.name]:
   q,p,line,pos,start,w,a,prev,h=d[i]
   rec=dict(q=q,p=p,line=line,i=pos,w=w)
   def prob(t):
    j=label(t);return zz[i,j]*(hist[t]+30*c[t]/tot[j])/(pc[j]+30)
   base=max(top+list(hist),key=prob);rec['base']=base
   for mode,seq in [('near',a),('far',prev)]:
    direct=Counter(seq);edits=Counter()
    for s in seq:
     for (x,y,side),n in op.items():
      for j in range(len(s)-len(x)+1):
       if (0 if j==0 else 2 if j+len(x)==len(s) else 1)!=side or s[j:j+len(x)]!=x:continue
       t=s[:j]+y+s[j+len(x):]
       if t:edits[t]+=n
    for name,cand in [('copy',direct),('edit',edits)]:
     den=sum(cand.values())
     rec[mode+name]=max([base]+list(cand),key=lambda t:.95*prob(t)+.05*cand[t]/den)
   out.append(rec)
  hist.update(w for w in r.words if w)
 write(D/(ed+'_forward_copy.tsv'),out)
 for key in ['base','nearcopy','nearedit','farcopy','faredit']:
  print(ed,key,len(out),sum(t[key]==t['w'] for t in out),sum(t[key]!=t['base'] for t in out))
for ed in ['ZL','IT']:run_copy(ed)
