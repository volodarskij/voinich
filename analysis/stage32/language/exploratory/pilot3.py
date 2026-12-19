exec(open('pilot2.py').read().split('for k in range(-3,5)')[0])
def features(w):
 return np.array([len(w),*[cat(w)==x for x in ('y','d','s','ch','sh','qo','o','#')],*[w[-1]==x for x in ('r','n','y','l','m','o')],*[w.startswith(x) for x in ('k','t','a','l','r')]])
for k in [-2,-1,0,1,2]:
 for label in ['cut','start']:
  data=[]
  for r in rs:
   for j,w in enumerate(r.words):
    if not w:continue
    if j==len(r.words)-1 or k<0 and (j==0 or j-k>=len(r.words)): continue
    i=j-k
    if i<0:continue
    if k>=0 and '<->' in r.cuts[i:j]:continue
    if k<0 and '<->' in r.cuts[j:i-1]:continue
    cut = i>0 and r.cuts[i-1]=='<->'
    if label=='cut' and i==0:continue
    if label=='start' and (k<0 or cut or r.start):continue
    data.append((r.p, cut if label=='cut' else i==0, features(w),w))
  ctr=collections.defaultdict(list)
  for p,l,x,w in data:
   if not l:ctr[p].append(x)
  vals=np.array([x-np.mean(ctr[p],0) for p,l,x,w in data if l and len(ctr[p])>=1])
  if len(vals):
   print(k,label,len(vals),np.round(vals.mean(0),2),np.round(vals.mean(0)/(0.001+vals.std(0))*len(vals)**.5,1))
   print(C(w for p,l,x,w in data if l and len(ctr[p])>=1).most_common(20))
