from groups import *
M=np.arange(288)
z=np.where(M%10==0,np.where(M%50==0,3,2),np.where(M%10==9,1,np.where(M%10==1,4,0)))
for L in 'AB':
 G=(lang==L)&(~D)
 b=x[G,:288]
 p=np.array([b[:,z==i].mean() for i in range(5)])
 print(L,'start p',p)
 W=np.array([1,1.4,0,-1.6,1.25])
 ll=(W[z]*(x[:,:288]-.5)).sum(1)
 for g in [G,K&(lang==L),D&(lang==L)&~K&(x.sum(1)<126),D&(lang==L)&~K&(x.sum(1)>=126)]:
  print(L,np.percentile(ll[g],[0,10,40,50,75,90,95,99,100]))
 for i in sorted(np.where((lang==L)&(~K))[0],key=lambda i:-ll[i])[28:38]:
  print(i,'tr' if i<96 else 'de',x[i].sum(),round(ll[i],2),wt[i][0],np.bincount(z,weights=x[i,:288]),Y[i],Q[i])
