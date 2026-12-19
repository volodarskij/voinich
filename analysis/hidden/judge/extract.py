from qsearch import *
def encode(probs,ys,bits=32):
    counts=np.maximum(probs>0,np.rint(32768*probs)).astype('int64').cumsum(1)
    r=np.arange(len(ys))
    up=counts[r,ys]
    low=counts[r,ys-1].copy()
    low[ys==0]=0
    M=1<<bits
    H=M//2
    Q=H//2
    l=0
    h=M
    n=0
    data=[]
    for a0,b0,c0 in zip(low.tolist(),up.tolist(),counts[:,-1].tolist()):
        R=h-l
        l,h=l+R*a0//c0,l+R*b0//c0
        while True:
            if h<=H:
                data.extend([0]+[1]*n)
                n=0
            elif l>=H:
                l-=H;h-=H
                data.extend([1]+[0]*n)
                n=0
            elif l>=Q and h<=M-Q:
                n+=1
                l-=Q;h-=Q
            else:break
            h*=2;l*=2
        if len(data)>=296:break
    return np.packbits(data[:len(data)//8*8]).tobytes()
if __name__=='__main__':
    for w in [32,48,64,24,28,40,52,56,60,30,31,33]:
        ss=[encode(pr,yy,w) for pr,yy in zip(p[clear],y[clear])]
        print(w,sum(bool(phrase(s)) for s in ss),[s[:15].hex(' ') for s in ss[:3]])
    print('messages')
    for j in np.flatnonzero(clear):
        s=encode(p[j],y[j])
        print(j,phrase(s) or s[:s[0]+1].decode(errors='replace'))
