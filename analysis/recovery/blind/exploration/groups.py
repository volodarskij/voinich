from read import *
import zlib
def check(u):
 m=u[0]
 return m<=32 and (zlib.crc32(u[1:1+m])==int.from_bytes(u[m+1:m+5],'big'))
K=np.array([check(bytes(v))for v in B])
R=H&~K
J=D&~H&~K
if __name__=='__main__':
 print('K',K.sum(),'R',R.sum(),'J',J.sum(), 'train',(~D).sum())
 print(np.where(good&~K))
 for k in [K,R,J,~D]:
  print('first byte',Counter(B[k,0]).most_common(20));print('second',Counter(B[k,1]).most_common(10))
  print('counts',np.bincount(x[k].sum(1)//5))
  print('head',np.int32(x[k,:64].mean(0)*100).reshape(-1,8))
  print('bytes',np.int32(x[k,:296].reshape(-1,37,8).mean((0,2))*100))
 for j in np.where(R)[0][:40]:
  print(j,lang[j],x[j].sum(),bytes(B[j]).hex(' '))
