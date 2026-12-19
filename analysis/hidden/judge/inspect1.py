import numpy as np
x=np.load('observed.npz')
a=x['W'][:,list(x['wn']).index('initialodd'),:].astype(int)
print(np.histogram(a.sum(1)[:320],np.arange(0,301,10)))
for i in np.flatnonzero(a[:320].mean(1)>.38)[:15]:
 print(i,' '.join(''.join(map(str,b)) for b in a[i,:128].reshape(-1,8)))
 print(np.packbits(a[i]).tobytes(),np.packbits(1-a[i]).tobytes())
print('large',a[:320][a[:320].mean(1)>.4,:256].mean(0).round(2).reshape(-1,16))
