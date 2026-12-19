from char import *
ii={1:[3,8,9,11,16,24,25,27,32,40,41,43,48],0:[0,1,2,4,10,12,13,14,17,26,28,29,30,33,42,44,45,46,49]}
def test(x):
 return x[:,ii[1]].sum(1)-x[:,ii[0]].sum(1)+len(ii[0])
def learn():
 S='qtyel'
 for j in range(6):
  a=test(np.isin(f,[letters.index(c)for c in S]).astype(int))
  g=np.where(H & (a>=np.percentile(a[H],60)))[0]
  print(S,len(g),np.bincount(a[H]))
  m=np.stack([np.bincount(f[g][:,ii[b]].ravel(),minlength=len(letters)) for b in [0,1]])
  print(' '.join(c+str(u)+'/'+str(v) for c,(u,v) in zip(letters,m.T)))
  S=''.join(c for c,(u,v)in zip(letters,m.T)if v>u*.7)
def show(S):
 x=np.isin(f,[letters.index(c)for c in S]).astype(int)
 a=test(x);m=a>24
 print(S,np.bincount(a[H]),np.bincount(a[~H]))
 print(np.packbits(x[m,:64],axis=1)[:25])
 print(np.int32(x[m,:64].mean(0).reshape(-1,8)*100))
 print(sorted(Counter(wt[k][j][:2]for k in np.where(m)[0]for z in [0,1] for j in ii[z] if x[k,j]!=z).items(),key=lambda p:-p[1])[:50])
if __name__=='__main__':
 learn()
 for S in ['qtyel','qtyelp','qtyelf']:
  show(S)
