from base import *
def feats(w):
 d={f'#{c}':w.count(c) for c in set(w)}
 for k in range(1,4):
  d['^'+w[:k]]=1; d[w[-k:]+'$']=1
 d['W'+w]=1
 d['length']=len(w)
 d['L'+str(len(w))]=1
 d['Lodd']=len(w)%2
 d['ascii']=sum(map(ord,w))%2
 d['vowel']=sum(c in 'aeioy' for c in w)%2
 return d
dic={w:feats(w) for w in set(chain(*wt))}
cnt=Counter(k for w in chain(*wt) for k in dic[w].keys())
keys=[k for k,v in cnt.most_common() if v>260]
keyix={k:i for i,k in enumerate(keys)}
M=np.zeros((len(wt),300,len(keys)),dtype='f')
for i,ws in enumerate(wt):
 for j,w in enumerate(ws):
  for k,v in dic[w].items():
   if k in keyix:M[i,j,keyix[k]]=v
def top(k,X,Y,n=10):
 z=(Y.mean(0)-X.mean(0))/np.maximum(1e-4,(Y.var(0)/len(Y)+X.var(0)/len(X))**.5)
 print(k, ' '.join('%s %.1f(%.3f/%.3f)'%(keys[j],z[j],X[:,j].mean(),Y[:,j].mean()) for j in np.argsort(-abs(z))[:n]))
if __name__=='__main__':
 for a,b in [(0,300),(0,50),(50,100),(100,150),(150,200),(200,250),(250,300)]:
  X=M[:,a:b].mean(1)
  top(a,X[~D],X[D])
  if b==300:
   for L in ['A','B']:top(L,X[~D&(lang==L)],X[D&(lang==L)])
 for a in [10,20,50,100,150,200]:
  X=M[:,:a].mean(1)-M[:,a:].mean(1)
  top('delta'+str(a),X[~D],X[D])
