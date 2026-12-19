"""Global and quarter-circle Fourier projections, no claim of significance."""
from caps import *
from spokes import band,T,K
def series():
    rgb=photo()
    bands=[]
    for ix,name in enumerate('GRB'):
        z=band(rgb[:,:,'RGB'.index(name)])
        bands.append(z)
        for w in (10,14,18):
            yield name,w,-z[50-w:51+w].mean(0)
    for w in (10,14,18):
        yield 'R-B',w,(bands[1]-bands[2])[50-w:51+w].mean(0)
    for h in (24,28,32):
        p=np.array([float(q['score']) for q in rows('tall') if int(q['height'])==h])
        yield 'bars',h,np.maximum(0,p)
    v=values()
    def kernel(x):
        z=np.array([np.exp(-.5*(signed(T-t)/.68)**2) for t in x])
        return z.sum(0)
    yield 'manual',0,kernel(v)
    for n in (24,48):
        loc=np.arange(n)*360/n+.4
        yield 'test',n,kernel(loc[(loc<248)|(loc>287)])
        yield 'perfect',n,kernel(loc)
def rank(v):
    a=abs(np.fft.rfft(v-v.mean()))**2
    return 2*a/(len(v)**2*np.var(v))
def main():
    allfreq=[];out=[]
    for name,w,y in series():
        for base,N in ((0,1),(0,4),(90,4),(180,4),(270,4)):
            z=y[20*base:20*base+K//N].astype(float)
            fr=rank(z)
            ix=np.arange(1,100//N+1)
            allfreq.extend([name,w,base,360//N,i*N,fr[i]] for i in ix)
            order=ix[np.argsort(-fr[ix],kind='stable')]
            main=np.array([np.argmax(fr[np.ceil(a/N).astype(int):b//N+1])+np.ceil(a/N).astype(int) for a,b in [(16,32),(36,64)]])
            out.append([name,w,base,360//N,*[int(j*N) for j in order[:3]],*[int(j*N) for j in main],
                        *[int(1+(fr[ix]>fr[f//N]).sum()) for f in (24,48)],*[fr[f//N] for f in (24,48)],fr[order[0]],fr[main[0]],fr[main[1]]])
            if (name,w) in [('G',14),('bars',28),('manual',0)] or base==0 and N==1 and name in ('test','perfect'):
                print(*out[-1][:11],*(round(e*100,2) for e in out[-1][11:]))
    table('frequencies','series w start size repetitions power',allfreq)
    table('leaders','series w start size top1 top2 top3 peak24 peak48 rank24 rank48 fract24 fract48 best max24 max48',out)
if __name__=='__main__':main()
