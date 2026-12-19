from detect2 import *
from modelprobe import *
def streams(ys,p):
 cum=np.cumsum(p,1)-p
 lo=cum[np.arange(len(ys)),ys]
 w=p[np.arange(len(ys)),ys]
 return np.sum(np.r_[1,w[:-1].cumprod()]*lo)
def get():
 ps=read('../public/challenge.jsonl')+read('../public/negative.jsonl')
 y=[];z=[]
 for j in range(0,len(ps),48):
    for yy,ii,p in predict(ps[j:j+48]):
        y.append(yy[:256]);z.append(p[:256])
 np.savez('symbol.npz',p=z,y=y)
if __name__=='__main__':
 get()
 x=np.load('symbol.npz')
 for j,(ys,p) in enumerate(zip(x['y'],x['p'])):
    if direct[j] or a[j].sum()>125:continue
    q=streams(ys[:64],p[:64])
    if not .04<q<.135:continue
    print(j,round(q,9),int(q*256**6).to_bytes(6,'big').hex(' '),round(q*256%1,5),''.join((ABC+' ')[i] for i in ys[:14]))
