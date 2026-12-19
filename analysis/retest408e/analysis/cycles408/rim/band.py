"""Post hoc replication with no character boxes or fixed number of labels."""
from lines import *
from colour import predicted,patterns,observations,orient,home,independent,product
from itertools import combinations
from collections import Counter
def edges(r,first):
    p=[z for z in rows('tilted') if int(z['first'])==first and int(z['rank'])<=11]
    a=np.sort([direction(float(z['angle']),float(z['offset']),r) for z in p])
    i=np.diff(a,append=a[0]+360).argmax()
    b=(a[i]+a[(i+1)%len(a)]+360*(i==len(a)-1))/2
    j=np.sort([*a,b%360])
    # First sector begins at the horizontal line pointing left.
    q=np.argmin(abs(j-270))
    c=np.r_[j[q:],j[:q+1]+360]
    assert 16<min(np.diff(c)) and max(np.diff(c))<48
    return c
def divide(a,method):
    s=np.sort(a)
    if method=='jump':p=np.argmax(np.diff(s))+1
    else:
        p=min(range(1,len(s)),key=lambda i:np.var(s[:i])*i+np.var(s[i:])*(len(s)-i))
    m=.5*(s[p]+s[p-1])
    return ''.join(str(int(u>m)) for u in a),m
def profile(g,ratio,first):
    e=edges(640,first)
    middle=(e[:-1]+e[1:])/2
    t=middle[:,None]+np.diff(e)[:,None]*np.linspace(-.5,.5,240)[None,:]*ratio
    # Measure only the high-pass filtered band on the actual pixels, then
    # use a common angular sampling step in multiples of sector width.
    r=np.arange(570,725)
    x,y=polar(t[:,None,:],r[None,:,None],sector_model(0))
    return r,sample(g,x-2600,y-515)
def main():
    raw=photo()[515:2475,2600:4700,1].astype(float)
    g=box(raw,16)-box(raw,1)
    gold=observations()[0]
    measures=[];diag=[];rat=[]
    for ratio,first in product((.60,.70,.80),(592,554,626)):
        r,z=profile(g,ratio,first)
        for cutoff in (11,14,17,20):
            d=(z>=cutoff).mean(2)
            for offset,span in product((-10,0,10),(80,100,120)):
                lo=645-span//2+offset;hi=lo+span
                p=d[:,(r>=lo)&(r<hi)]
                y=p.cumsum(1);w=np.c_[y[:,49:50],y[:,50:]-y[:,:-50]]/50
                for label,scores in [('mean',p.mean(1)),('peak',w.max(1))]:
                    on=np.array([s=='1' for s in gold])
                    margin=scores[on].min()-scores[~on].max()
                    for method in ('jump','variance'):
                        bits,m=divide(scores,method)
                        diff=sum(a!=b for a,b in zip(bits,gold))
                        measures.append([first,ratio,cutoff,lo,hi,label,method,bits,bits.count('1'),diff,margin,m])
                        if (ratio,first,cutoff,offset,span)==(.7,592,14,0,100):
                            print(label,method,bits,diff,np.round(scores*100,2),'cut',round(m*100,2))
                            e=edges(640,first)
                            for i,s in enumerate(scores):
                                diag.append([label,method,i+1,e[i]%360,e[i+1]%360,s,m,int(bits[i]),int(gold[i])])
            if (ratio,first,cutoff)==(.7,592,14):
                for i,t in enumerate(d):
                    for a,b in zip(r,t):rat.append([i+1,a,b])
    table('band','first width threshold low high score method bits n errors margin cut',measures)
    table('separation','score method id start end value cut inferred human',diag)
    table('ink_profile','id radius dark_share',rat)
    print('counts',Counter(q[-3] for q in measures),'positive margin',sum(q[-2]>0 for q in measures)//4,'/',len(measures)//4)
    for k in ('jump','variance'):
        for l in ('mean','peak'):
            print(l,k,Counter(q[-3] for q in measures if q[6]==k and q[5]==l))
def conditions():
    front,hue=observations()
    allsets=[''.join(str(int(i in which)) for i in range(12)) for which in combinations(range(12),7)]
    seqs=sorted({orient('001010101111',k,d) for k,d in product(range(12),(1,-1))})
    direct={orient('001010101111',k,1) for k in range(12)}
    allhouses=[(orient(home,o-1,d),m) for cat,o,d,code,m in patterns(7) if cat=='houses']
    val={m for s,m in allhouses}
    shared={m for s,m in allhouses if hue in (predicted(s,False,True),predicted(s,True,True))}
    def count(bits,classes):
        return Counter(v for v,x in zip(classes,bits) if x=='1')
    u=rows('levels');body=[r['body'] for r in u];tot=[r['total'] for r in u]
    details=[];stats=[]
    for method,classes in [('all',['*']*12),('body',body),('total',tot),('colors',hue),('body_hue',list(zip(body,hue))),('rotate',None)]:
        sample=independent(front) if classes is None else [z for z in allsets if count(z,classes)==count(front,classes)]
        for code in sample:
            details.append([method,code,int(code in val),int(code in shared),int(code in seqs),int(code in direct)])
        stats.append([method,len(sample),*[sum(x[j] for x in details if x[0]==method) for j in (2,3,4,5)]])
    print(stats)
    for n,t in (('room_trials',details),('room',stats)):
        table(n,'mode '+('mask ' if n.endswith('trials') else 'total ')+'houses plus_swap both direct',t)
if __name__=='__main__':main();conditions()

