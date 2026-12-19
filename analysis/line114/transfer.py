from common import *
def pairs():
 for p in np.unique(pages):
  prev=None;hist=[]
  for i in sorted(np.where(pages==p)[0],key=lambda i:int(names[i].split('.')[1])):
   n=int(names[i].split('.')[1])
   if prev!=n-1:hist=[]
   for w in words[i]:
    if min(w)>1:
     for d,(l,v) in enumerate(reversed(hist[-16:]),1):
      if min(v)>1:yield int(split[i]==2),int(i!=l),d,min(len(w),7),v[-1],w[0]
    hist.append((i,w))
   prev=n
a=np.array(list(pairs()))
out=[]
def prob(x,prior):return (x+12*prior)/(12+x.sum(-1,keepdims=True))
for cross in [0,1]:
 for d in range(1,17):
  t=a[(a[:,1]==cross)&(a[:,2]==d)]
  h=np.zeros((8,D,D));i,j,k=t[t[:,0]==0,3:].T
  np.add.at(h,(i,j,k),1)
  n,l,y=t[t[:,0]==1,3:].T
  if len(y)==0:continue
  g=h.sum((0,1));g=(g+.5)/(g.sum()+.5*D)
  b=prob(h.sum(1)[n],g);e=prob(h.sum(0)[l],g)
  q=prob(h[n,l],(b+e)/2)
  out.append(['cross' if cross else 'line',d,len(i),len(y),*metric(b,y),*metric(q,y)])
save('transfer','kind lag train test lengthHits lengthAccuracy lengthBits lagHits lagAccuracy lagBits',out)
