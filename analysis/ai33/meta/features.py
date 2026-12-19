"""Mechanism invariants. No trained alphabet, book id or language supplied."""
import numpy as np
from make import N


def entropy(count):
    p=count[count>0]/count.sum()
    return float(-p @ np.log2(p))


def table(x,y,n=27):
    return np.bincount(x*n+y,minlength=n*n).reshape(n,n)


def dependence(x,y,n=27):
    m=table(x,y,n)
    return entropy(m.sum(0))+entropy(m.sum(1))-entropy(m)


def profiles(m):
    # Compare left and right environments of two signs independently of names.
    sides=[]
    for a in [m[:26],m.T[:26]]:
        p=np.sqrt(a/(a.sum(1,keepdims=True)+1e-10))
        sides.append(p@p.T)
    freq=m[:26].sum(1)
    ok=np.triu((freq[:,None]>=45)&(freq[None,:]>=45),k=1)
    i,j=np.where(ok)
    sim=(sides[0]+sides[1])[i,j]/2
    if not len(sim):
        return [0]*5,('',0,0)
    index=int(sim.argmax())
    name=''.join(sorted([chr(97+i[index]),chr(97+j[index])]))
    return [sim.max(),np.sort(sim)[-3:].mean(),sim.mean(),
            (sim>.94).mean(),(sim>.98).mean()],(name,float(sim.max()),len(sim))


def stats(words):
    assert len(words)==N and all(w.isascii() and w.isalpha() and w.islower() for w in words)
    # First expert, spelling and sign contexts.
    x=np.frombuffer(('{'.join(words)+'{').encode(),dtype=np.uint8).astype(np.int32)-97
    m=table(x,np.roll(x,-1))
    f=m[:26].sum(1)
    signs=np.sort(f/f.sum())[::-1]
    a=[(f>0).sum(),(f>=10).sum(),entropy(f),*signs[:4],signs[10:].sum(),
       m[:26,:26].trace()/f.sum(),entropy(m)-entropy(m.sum(1))]
    sim,pair=profiles(m)
    a+=sim
    for side in [m,m.T]:
        conditional=side[:26]/np.maximum(f[:,None],1)
        p=conditional.max(1)
        a+=[(side[:26]>0).sum(),entropy(side[26]),p.max(),
            ((p>.9)*f).sum()/f.sum(),(p*f).sum()/f.sum()]
    gx=np.r_[26,x]
    gram=gx.astype(np.int64)
    can_use=np.ones(len(gx),dtype=bool)
    prev=entropy(m.sum(1))
    for k in range(2,7):
        gram=gram[:-1]*27+gx[k-1:]
        # Exclude n-grams with an internal separator, retaining word edges.
        can_use=can_use[:-1]
        if k>=3:
            can_use &= (gx[k-2:-1]!=26)
        counts=np.unique(gram[can_use],return_counts=True)[1]
        if not len(counts):
            a+=[0.,0.,0.]
            continue
        h=entropy(counts)
        a+=[h-prev,len(counts)/counts.sum(),(counts==1).sum()/len(counts)]
        prev=h
    # Second expert, types and repetitions regardless of position.
    v,ids,freq=np.unique(words,return_inverse=True,return_counts=True)
    b=[len(v)/N,entropy(freq),freq.max()/N,
       (freq==1).sum()/N,(freq==2).sum()/N,(freq>=5).sum()/N,
       (freq@freq-N)/N/(N-1)]
    lengths=np.array(list(map(len,words)),dtype=np.int32)
    b += [lengths.mean(),lengths.std(),(lengths%2==0).mean(),(lengths%3==0).mean(),
          (lengths>10).mean(),*(np.bincount(lengths,minlength=8)[1:7]/N)]
    start=np.r_[0,np.cumsum(lengths+1)[:-1]]
    end=start+lengths-1
    head=x[start]
    tail=x[end]
    b += [entropy(np.bincount(z,minlength=27)) for z in [head,tail,lengths]]
    b += [dependence(head,tail),dependence(head,np.minimum(lengths,26)),
          dependence(tail,np.minimum(lengths,26)),(head==tail).mean(),
          (lengths[freq[ids]>1].mean() if freq.max()>1 else 0)]
    # Third expert, adjacent words and spatial controls.
    c=[]
    row=np.arange(N)//8
    for coordinate in (np.arange(N)%8,row%12,row//12):
        c += [dependence(coord,coordinate) for coord in [head,tail,np.minimum(lengths,26)]]
        c += [np.std(np.bincount(coordinate,weights=lengths)/np.bincount(coordinate))]
    for lag in (1,29):
        bigram=ids[:-lag]*N+ids[lag:]
        bc=np.unique(bigram,return_counts=True)[1]
        c+=[(bc>1).sum()/N,entropy(bc),bc.max()/N,
            dependence(tail[:-lag],head[lag:]),dependence(head[:-lag],head[lag:]),
            dependence(tail[:-lag],tail[lag:]),
            dependence(np.minimum(lengths[:-lag],26),np.minimum(lengths[lag:],26))]
    # Equal or single-edit? Common prefix + suffix must cover max(lengths)-1.
    # This recognizes insertion, deletion and substitution, with exact matches removed.
    def overlap(i,j):
        width=lengths.max()+1
        offsets=np.arange(width)
        l1=lengths[i]; l2=lengths[j]
        ok=(np.abs(l1-l2)<=1)&(ids[i]!=ids[j])&(np.minimum(l1,l2)>=2)
        ii=i[ok];jj=j[ok]
        k=np.minimum(lengths[ii],lengths[jj])
        pref=(x[(start[ii,None]+offsets).clip(max=len(x)-1)]!=
              x[(start[jj,None]+offsets).clip(max=len(x)-1)])
        suff=(x[end[ii,None]-offsets]!=x[end[jj,None]-offsets])
        pref[np.arange(len(ii)),k]=True
        suff[np.arange(len(ii)),k]=True
        close=(pref.argmax(1)+suff.argmax(1)>=np.maximum(lengths[ii],lengths[jj])-1)
        edits=np.zeros(len(ok),dtype=bool)
        edits[ok]=close
        return edits
    ii=[];jj=[]
    for lag in (1,2,7,8,9,16,45,96,301):
        i=np.arange(N-lag)
        if lag in (1,2):
            i=i[i//8==(i+lag)//8]
        ii.append(i);jj.append(i+lag)
    edits=overlap(np.concatenate(ii),np.concatenate(jj))
    offset=0
    for i,j in zip(ii,jj):
        c+=[(ids[i]==ids[j]).mean(),edits[offset:offset+len(i)].mean(),
            (head[i]==head[j]).mean(),(tail[i]==tail[j]).mean(),
            (lengths[i]==lengths[j]).mean()]
        offset+=len(i)
    for size in (8,96):
        pc=np.unique(ids+(np.arange(N)//size)*N,return_counts=True)[1]
        c += [len(pc)/N, (pc@pc-N)/N/(size-1)]
    return np.asarray(a+b+c,dtype=np.float32),[len(a),len(b),len(c)],pair
