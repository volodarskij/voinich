from groups import *
M=np.arange(300)
z=np.where(M%10==0,np.where(M%50==0,3,2),np.where(M%10==9,1,0))
for L in 'AB':
 G=(lang==L)&(~D)
 b=x[G]
 p=np.array([b[:,z==i].mean() for i in range(4)])
 print(L,'start p',p)
 W=np.log((1-p)/p)
 for j in range(20):pass
 ll=(np.log(.5/(1-p[z]))+W[z]*x)[:,:288].sum(1)
 for g in [G,K&(lang==L),D&(lang==L)&~K]:
  print(L,np.percentile(ll[g],[0,10,40,50,75,90,95,99,100]))
 print('top')
 for i in sorted(np.where((lang==L)&(~K))[0],key=lambda i:-ll[i])[20:40]:
  print(i,'tr' if i<96 else 'de',x[i].sum(),round(ll[i],2),wt[i][0],np.bincount(z,weights=x[i]),Y[i],Q[i])
