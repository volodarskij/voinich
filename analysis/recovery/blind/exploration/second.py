from groups import *
from metrics import *
P=(x.sum(1)>127)&D&~K
N=D&~P&~K
if __name__=='__main__':
 print(P.sum(),N.sum())
 for G in [P,N,K,~D]:
  print('groups',G.sum(),Counter(lang[G]))
  for i in [0,1,2,3,4,5,6,7,8,9,10,11,50,100,150,200,250]:
   print(i,' '.join(f'{c}{n}' for c,n in Counter(wt[k][i][0]for k in np.where(G)[0]).most_common()))
 for a,b in [(0,300),(0,1),(1,10),(0,50),(50,100),(100,150),(150,200),(200,250),(250,300)]:
  X=M[:,a:b].mean(1)
  top(a,X[~D],X[N])
  if b==300:
   for L in ['A','B']:top(L,X[~D&(lang==L)],X[N&(lang==L)])
 for a in [10,20,50,100,150,200]:
  X=M[:,:a].mean(1)-M[:,a:].mean(1)
  top('delta'+str(a),X[~D],X[N])
