from clear import *
S='ehilmpqty'
x=np.isin(f,[letters.index(c)for c in S]).astype(int)
a=test(x); B=np.packbits(x,axis=1)
good=np.isin(B[:,1],[208,209])
if __name__=='__main__':
 for j in np.where((a>24)|good)[0]:
  b=bytes(B[j]);n=b[0]
  print(j,a[j],n,b[1:1+n].decode(errors='replace'),b[1+n:5+n].hex())
