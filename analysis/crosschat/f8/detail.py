from align import *
from source import fol
def layout(ed,page,gram):
    cut=0.43 if page=='f8r' else .45
    groups=defaultdict(list)
    for w in fol(page)['words']:
        if w[2]:groups[w[0].split('.w')[0]].append(w)
    items=[]
    for r in read(ed):
        if r.kind!='P0' or r.p!=page:continue
        L=groups[r.name]
        current=[]
        def flush():
            if current:
                s=''.join(w for w,x in current)
                units=[s[i:i+4] for i in range(len(s)-3)] if gram else [w for w,x in current]
                if units:items.append((r.line,np.mean([x for w,x in current])>cut,units))
                current.clear()
        for i,w in enumerate(r.words):
            if i and r.cuts[i-1] not in ['.',',']:flush()
            if not w or re.search('cheai*n$',w):flush();continue
            box=L[min(len(L)-1,int((i+.5)*len(L)/len(r.words)))][2]
            current.append((w,(box[0]+box[2])/(2*fol(page)['width'])))
        flush()
    seq=[];parts=[]
    for l,x,units in items:
        parts.append((l,x,list(range(len(seq),len(seq)+len(units)))))
        seq.extend(units)
    def order(prior):
        rows=sorted(parts,key=lambda t:prior[t[0]])
        modes=[rows,sorted(rows,key=lambda t:t[1]),sorted(rows,key=lambda t:not t[1])]
        return [[i for l,x,ix in m for i in ix] for m in modes]
    return np.array(seq),order
for ed in ['ZL','IT']:
 for gram in (True,):
    a,f=layout(ed,'f8r',gram);b,g=layout(ed,'f8v',gram)
    rng=np.random.default_rng(312)
    obs=np.arange(24)
    P=np.array([g(obs)]+[g(rng.permutation(obs))for i in range(999)])
    S=(3*(a[:,None]==b)).astype(np.int32) if gram else matrix(a,b,True)
    arr=np.array([score(np.ascontiguousarray(S[j]),P.reshape(-1,len(b))).reshape(1000,3,2) for j in f(obs)])
    print(ed,arr[:,0,:,0], (arr[:,:,:,0]>=arr[:,0:1,:,0]).mean(1))
    best=arr.max(axis=(0,2))
    print(ed,'grams' if gram else 'words','max',best[0],'null',best[1:].mean(0),'p',(best>=best[0]).mean(0),flush=True)
