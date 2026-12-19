from geometry import *
import itertools
K=7200
BINS=K/360.
T=np.arange(K)/BINS
REF=1178
def band(g,lo=-50,hi=50):
    v=np.arange(lo,hi+1)
    return sample(g,*polar(T[None,:],(v+REF)[:,None]))
def line_field(g,h=28,bg=6):
    p=band(g)
    s=(p*2+np.roll(p,1,1)+np.roll(p,-1,1))/4
    s=(np.roll(s,bg,1)+np.roll(s,-bg,1))*.5-s
    s=np.clip(s,-25,55).astype('float32')
    best=np.full(K,-1.e6);offset=np.zeros(K);angle=np.zeros(K)
    for slope in np.linspace(-.55,.55,13):
        rows=np.floor(np.arange(-50,51)*slope).astype(int)
        e=np.array([np.roll(line,-d) for line,d in zip(s,rows)])
        cs=np.vstack((np.zeros((1,K)),np.cumsum(e,axis=0,dtype=np.float64)))
        for dx in np.arange(-10,11,2):
            a=50+int(dx)-h//2
            q=np.arange(a,a+h+1,h//4)
            low=np.diff(cs[q],axis=0).min(0)/(h/4)
            shift=int(np.floor(dx*slope))
            low=np.roll(low,shift)
            mask=low>best
            best[mask]=low[mask];offset[mask]=dx;angle[mask]=slope
    return best,offset,angle
def select(s,floor=7,sep=6):
    pick=(s>=np.roll(s,1))&(s>np.roll(s,-1))&(s>=floor)
    cand=np.flatnonzero(pick)
    out=[];dead=np.zeros(K,bool)
    for u in cand[np.argsort(-s[cand],kind='stable')]:
        if dead[u]:continue
        out.append(u)
        dead[(u+np.arange(-sep,sep+1))%K]=True
    return np.array(sorted(out))
def groups(ix,gap=27,n=2):
    if not len(ix):return []
    k=np.argmax(np.diff(np.r_[ix,ix[0]+K]))+1
    v=np.r_[ix[k:],ix[:k]+K]
    return sorted([i for i in np.split(v,np.flatnonzero(np.diff(v)>gap)+1) if len(i)>=n],key=lambda q:q.mean()%K)
def values(q):
    return [f6(q.mean()%K/BINS),f6(q[0]%K/BINS),f6(q[-1]%K/BINS),len(q)]
def main():
    g=photo()[:,:,1]
    strength=[];stats=[];spikes=[];resolution=[]
    for h in (24,28,32):
        best,off,sl=line_field(g,h)
        strength.extend(zip([h]*K,T,best,off,sl))
        for floor,sep,gap in itertools.product((4,5.5,7,9,12),(5,6,7),(22,27,32)):
            ix=select(best,floor,sep)
            q=groups(ix,gap)
            align=[values(z) for z in q]
            stats.append([h,floor,sep,gap,len(ix),len(q),sum(v[0]>248 and v[0]<287 for v in align),sum(178<v[0]<244 for v in align)])
            if (h,floor,sep,gap)==(28,7,6,27):
                for i,z in enumerate(q,1):
                    resolution.append([i,*values(z),max(best[z%K]),min(best[z%K])])
                print(' '.join(f'{r[1]:.1f}/{r[4]}' for r in resolution))
                print('number',len(q),len(ix))
                tags={u%K:i for i,z in enumerate(q,1) for u in z}
                spikes.extend([v,T[v],best[v],off[v],sl[v],tags.get(v,'')] for v in ix)
    table('tall','height angle score dy slope',strength)
    table('bars','bin angle score dy slope group',spikes)
    table('runs','number angle first last n best weak',resolution)
    table('robust','height floor separation gap strokes groups fold southwest',stats)
if __name__=='__main__':main()
