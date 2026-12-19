from infrared import *
IR=arr(T/'ir.jpg',2.45)
Y=arr(T/'f116v.jpg')
s=1.865
for cx,cy in [(654,586),(697,580),(780,556),(850,567)]:
 x=775+s*(cx-710)
 y=753+s*(cy-515)
 for radius in [14,22,33]:
    dx=np.arange(-round(s*radius),round(s*radius)+1)
    offsets=np.rint(dx/s).astype(int)
    q=Y[np.ix_(cy-370+offsets,cx-430+offsets)]
    width=round(s*radius)+24
    X=IR[round(y)-width:round(y)+width+1,round(x)-width:round(x)+width+1]
    M=cc(X,q)
    j,i=np.unravel_index(M.argmax(),M.shape)
    print(cx,cy,radius,'r',round(float(M[j,i]),4),'shift',i-24,j-24,'predicted',round(x),round(y))
