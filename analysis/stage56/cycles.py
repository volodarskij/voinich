from source import *
rng=np.random.default_rng(56)
periods=table('periods.tsv','sample split slot period n1 n2 observed null z p_max')
joint=table('joint.tsv','sample split periods lcm pairs exact expected p_upper phase_z phase_p')
repeat=table('repeat.tsv','sample split slot triples repeats null p_upper')
examples=table('sequences.tsv','sample split slot sequence count first second')
B=499
def setup(b,t):
    g=runs(b,t)
    ids=np.repeat(np.arange(len(g)),list(map(len,g)))
    a=[w for group in g for w in group]
    # Shuffle only interior words of length >=3 within the original row.
    sets=defaultdict(list)
    for i,(w,loc,slot,edge) in enumerate(a):
        if len(w)>=3 and not edge:sets[loc,ids[i]].append(i)
    order=np.tile(np.arange(len(a),dtype=np.int32),(B+1,1))
    for ix in sets.values():
        if len(ix)>1:order[1:,ix]=np.array(ix)[rng.random((B,len(ix))).argsort(1)]
    ok=np.array([len(w)>=3 for w,loc,slot,e in a])
    def at(k):
        return np.flatnonzero((ids[k:]==ids[:-k])&ok[k:]&ok[:-k])
    return a,order,at,ok
for b,t in [('ZL',True),('ZL',False),('IT',False)]:
    sample='train' if t else b
    a,order,at,ok=setup(b,t)
    if t:chosen={}
    for how in ['ends','thirds']:
        parts=[split(w,how) for w,_,_,_ in a]
        selected=[]
        for index,col in enumerate([*zip(*parts),[w for w,_,_,_ in a]]):
            slot=['start','middle','end','word'][index]
            codes=np.unique(col,return_inverse=True)[1]
            y=codes[order].astype(np.int32)
            if index<3:
                sims={}
                for k in sorted(set(range(2,17))|set(range(4,33,2))):
                    ix=at(k)
                    sims[k]=(y[:,ix]==y[:,ix+k]).sum(1)
                scores=np.array([(sims[k]+sims[2*k])/(len(at(k))+len(at(2*k))) for k in range(2,17)])
                z=(scores-scores.mean(1,keepdims=True))/np.maximum(scores.std(1,keepdims=True),1e-12)
                if t:chosen[how,slot]=z[:,0].argmax()+2
                k=chosen[how,slot]
                selected.append(z[k-2])
                for i,v in enumerate(scores):
                    periods.writerow([sample,how,slot,i+2,len(at(i+2)),len(at(2*i+4)),v[0],v[1:].mean(),z[i,0],np.mean(z.max(0)>=z[i,0]-1e-10)])
            ix=at(2);ix=ix[ok[ix+1]]
            # Count occurrences beyond the first of each distinct three-state sequence.
            m=int(codes.max()+1)
            key=(y[:,ix].astype(np.int64)*m+y[:,ix+1])*m+y[:,ix+2]
            reps=np.array([len(ix)-len(np.unique(v)) for v in key])
            repeat.writerow([sample,how,slot,len(ix),reps[0],reps[1:].mean(),np.mean(reps>=reps[0])])
            for seq,n in Counter(key[0]).most_common(5):
                if n<2:continue
                ii=ix[key[0]==seq]
                examples.writerow([sample,how,slot,'/'.join(col[ii[0]:ii[0]+3]),n,*[a[l][1]+'#'+str(a[l][2]) for l in ii[:2]]])
        ks=[int(chosen[how,h]) for h in ('start','middle','end')]
        L=math.lcm(*ks)
        ix=at(L)
        v=(y[:,ix]==y[:,ix+L]).sum(1)
        u=np.sum(selected,axis=0)
        joint.writerow([sample,how,','.join(map(str,ks)),L,len(ix),v[0],v[1:].mean() if len(ix) else '-',np.mean(v>=v[0]) if len(ix) else '-',u[0],np.mean(u>=u[0]-1e-10) if not t else '-'])
        print(sample,how,ks,L,len(ix))
