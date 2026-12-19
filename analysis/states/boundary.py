from hmm import *
# Learn boundary rates from training lines. HMM never sees word IDs.
def infer(M):
 pi,A,B=[M[key] for key in ('pi','A','B')]
 pairs=np.zeros((len(signs)**2,3));train=np.zeros((64,3));base=np.zeros((len(signs),3));out=[]
 for i,s in enumerate(X):
  n=lens[i];s=s[:n];w=W[i,:n]
  left=[pi];right=[np.ones(len(pi))]
  for v in s[:-1]:left.append(norm(left[-1]*B[v])@A)
  for v in s[:0:-1]:right.append(A@norm(right[-1]*B[v]))
  post=norm(np.array(left)*right[::-1]*B[s])
  j=np.flatnonzero(s[1:-1]>1)+1
  t=np.stack([np.ones(len(j)),w[j]!=w[j-1],w[j]!=w[j+1]],1)
  pair=s[j-1]*len(signs)+s[j]
  if split[i]<2:
   np.add.at(pairs,pair,t)
   train+=post[j].T@t;np.add.at(base,s[j],t)
  else:out.append((s[j],t[:,1:],post[j],pair))
 def smooth(z):return (z[:,1:]+.5)/(z[:,0:1]+1)
 return np.vstack([np.column_stack([s,t,smooth(base)[s],h@smooth(train),smooth(pairs)[pair,0]]) for s,t,h,pair in out])
a,b=[infer(np.load(P/f'h64_{seed}_2.npz')) for seed in [17,71]]
r=(a+b)/2;out=[]
for glyph in ['all','d','o','a','l','q']:
 x=r if glyph=='all' else r[r[:,0]==list(signs).index(glyph)]
 for j,side in enumerate(['start','end']):
  y=x[:,j+1]
  for k,model in [(3,'glyph'),(5,'state')]+([(7,'pair')] if j==0 else []):
   v=x[:,j+k];out.append([glyph,side,model,len(y),int(y.sum()),(y==(v>=.5)).mean(),-np.log2(np.where(y,v,1-v)).mean()])
save('boundary','glyph position model n positive accuracy bits',out)
