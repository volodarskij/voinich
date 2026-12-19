from groups import *
np.set_printoptions(suppress=True,precision=2)
def calc(ii,M=x):
 s=M[ii].astype(float)*2-1
 ss=s[:,:264]
 print('i',len(s),'bias',ss.mean(),ss.mean(0).std())
 print('lag',np.round([(ss[:,:-j]*ss[:,j:]).mean() for j in range(1,33)],3))
 sim=(ss@ss.T)/264
 print('sim',np.percentile(sim[sim<1],[0,10,50,90,99,100]))
 print('singular',np.linalg.svd(ss,compute_uv=False)[:8])
P=(x.sum(1)>127)&D&~K
N=D&~P&~K
for g in [K,P,N,~D]:calc(g)
for i in np.where(D&~K&(x.sum(1)>100)&(x.sum(1)<138))[0]:
 print(i,lang[i],x[i].sum(),x[i,:288].sum(),(x[i,:-1]*x[i,1:]).sum(), np.bincount(x[i,::10]),wt[i][0],Q[i],Y[i],bytes(B[i,:8]).hex())
for t in [P,K,N,~D]:
 print('words %d'%t.sum())
 print((x[t].reshape(-1,6,50).mean((0,1))*100).round().reshape(5,10))
