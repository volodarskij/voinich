from sim import *
# Follow-up: keep observed forms, page and exact word lengths.
seq=[];pairs=[];groups=defaultdict(list)
for p,page in enumerate(target):
 for row in page:
  prev=None
  for w in row:
   if w:
    i=len(seq);seq.append(w);groups[p,len(w)].append(i)
    if prev is not None:pairs.append((prev,i))
    prev=i
   else:prev=None
left,right=np.array(pairs).T
F=np.array([w[0] for w in seq]);L=np.array([w[-1] for w in seq])
def mutual(x,y):
 b=np.bincount(x*D+y,minlength=D*D).reshape(D,D)
 return entropy(b.sum(0))+entropy(b.sum(1))-entropy(b)
def score(order):
 a,b=order[left],order[right]
 return [mutual(x[a],y[b]) for x,y in [(L,F),(F,F),(L,L),(F,L)]]
rng=np.random.default_rng(777)
z=np.arange(len(seq));scores=[score(z)]
for _ in range(4999):
 for g in groups.values():z[g]=rng.permutation(g)
 scores.append(score(z))
arr=np.array(scores);m=arr[1:].mean(0);sd=arr[1:].std(0);Z=(arr-m)/sd;mx=Z[1:].max(1)
save('links','pair n actualBits nullMean excess pMax',([name,len(pairs),arr[0,i],m[i],arr[0,i]-m[i],(1+(mx>=Z[0,i]).sum())/len(arr)] for i,name in enumerate(['end-start','start-start','end-end','start-end'])))
