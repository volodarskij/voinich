from base import *
letters='acdefghiklmnopqrsty'
f=np.array([[letters.index(w[0]) for w in ws]for ws in wt])
l=np.array([[letters.index(w[-1]) for w in ws]for ws in wt])
Y=(f==letters.index('y')).sum(1);Q=(f==letters.index('q')).sum(1)
H=(Y+Q>90)&D
if __name__=='__main__':
 print(np.bincount((Y+Q)[~D]//5),np.bincount((Y+Q)[D]//5))
 for g in [~D,D,H,D&~H]:
  print('n',g.sum())
  for c in ['y','q','qy','qty','qsty','qst','oy','opqsty','aqy','d','k','s','c']:
   x=np.isin(f[g],[letters.index(i) for i in c])
   print(c,np.bincount(x.sum(1)//10),[(i,round(np.std(x.reshape(len(x),-1,i).mean(1))*np.sqrt(len(x)*300/i),2)) for i in [2,3,4,5,6,10,12,15,20,25,30]])
