from tokens import *
from itertools import combinations
def forms(w,side):
 for k in range(min(3,len(w)-2)+1):
  yield (w[k:],w[:k]) if side==0 else (w[:len(w)-k],w[len(w)-k:])
def merge(stem,a,side):return a+stem if side==0 else stem+a
def learn(tr):
 freq=Counter(w for w,*_ in tr)
 support=Counter();alternatives=defaultdict(list);by=defaultdict(set)
 for w in freq:
  for side in (0,1):
   for stem,aff in forms(w,side):by[side,stem].add(aff)
 for (side,stem),aff in by.items():
  for a,b in combinations(sorted(aff),2):support[side,a,b]+=1
 for (side,a,b),n in support.items():
  if n>=20:
   for f,g in ((a,b),(b,a)):alternatives[side,f].append((g,n))
 return freq,support,alternatives
def binary(tr,te):
 freq,support,alts=learn(tr)
 out=[];selected=defaultdict(list);ind=defaultdict(list)
 for splitID,rows in enumerate((tr,te)):
  for w,l,r,i,j in rows:
   for s,ctx in [(0,l[-1] if l else 0),(1,r[0] if r else 0)]:
    if not ctx:continue
    for stem,a in forms(w,s):
     for b,n in alts[s,a]:
      if merge(stem,b,s) in freq and w in freq:
       pair=(s,min(a,b),max(a,b))
       ind[splitID,pair].append((stem,ctx,int(a==pair[2])))
 for pair,n in support.most_common():
  if n<20:break
  s,a,b=pair;train=ind[0,pair];test=ind[1,pair]
  if not train or not test:continue
  z=np.zeros((D,2));st=defaultdict(lambda:np.zeros(2))
  for x,c,h in train:z[c,h]+=1;st[x][h]+=1
  p=(z.sum(0)+1)/(z.sum()+2)
  def estimates(c):
   return (z[c]+20*p)/(z[c].sum()+20)/p
  base=[];model=[]
  for x,c,h in test:
   q=st[x]+2*p;q=q/q.sum();r=q*estimates(c);r/=r.sum()
   base.append(q[h]);model.append(r[h])
  u,v=map(np.array,(base,model));gain=np.log2(v/u).mean()
  # rule selection only from training evidence, before inspecting held-out gain
  N=sum(z.sum(1)>=10);delta=np.max(abs((z[:,1]+20*p[1])/(z.sum(1)+20)-p[1]))
  if delta>=.15 and N>=3:
   for f in [a,b]:
    if f:selected[s,f].append((pair,n))
  out.append(['prefix' if s==0 else 'suffix',show(a),show(b),n,len(train),round(delta,4),len(test),sum(int((p>.5) or (p==.5 and row[2]==0)) for p,row in zip(u,test)),sum(int((p>.5) or (p==.5 and row[2]==0)) for p,row in zip(v,test)),gain])
 return out,selected
def stripped(w,selected):
 opts=[]
 for side in [0,1]:
  for x,a in forms(w,side):
   if a and (side,a) in selected:opts.append((max(n for k,n in selected[side,a]),len(a),x))
 return max(opts)[2] if opts else w
def allrules(tr):
 # Fixed empirical rules. No test eligibility filter.
 freq,support,alts=learn(tr)
 z=defaultdict(lambda:np.zeros((D,2)))
 for w,l,r,*_ in tr:
  for s,ctx in [(0,l[-1] if l else 0),(1,r[0] if r else 0)]:
   if ctx:
    for x,a in forms(w,s):
     for b,n in alts[s,a]:
      if merge(x,b,s) in freq:
       key=(s,min(a,b),max(a,b));z[key][ctx,int(a==key[2])]+=1
 sel=defaultdict(list)
 for (s,a,b),t in z.items():
  p=(t[:,1].sum()+1)/(t.sum()+2)
  if sum(t.sum(1)>=10)>=3 and max(abs((t[:,1]+20*p)/(t.sum(1)+20)-p))>=.15:
   for f in (a,b):
    if f:sel[s,f].append(((s,a,b),support[s,a,b]))
 return sel
if __name__=='__main__':
 train,te=data(2);out,_=binary(train,te);selected=allrules(train)
 save('alternations','side first second stems trainExamples trainShift tests baseHits contextHits bitSaving',out)
 save('selected','side piece maxSupport',(['prefix' if s==0 else 'suffix',show(f),max(v for k,v in entries)] for (s,f),entries in selected.items()))
 known=set(w for w,*_ in train);targets=Counter(w for i in np.where(split==2)[0] for w in S[i] if w)
 roots={stripped(w,selected) for w in known}
 reduced=Counter()
 for w,n in targets.items():reduced[stripped(w,selected)]+=n
 print('selected',len(selected),'train',len(known),len(roots),'test',len(targets),len(reduced),'new types',sum(w not in known for w in targets),'recovered',sum(w not in known and stripped(w,selected) in roots for w in targets))
 save('stems','word count reduced seenWord seenStem',([show(w),n,show(stripped(w,selected)),int(w in known),int(stripped(w,selected) in roots)] for w,n in targets.most_common()))
