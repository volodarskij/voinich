from align import *
from source import fol
from difflib import SequenceMatcher
def cols(page,k):
    rs=[{r.name:r for r in read(ed) if r.kind=='P0' and r.p==page} for ed in ['ZL','IT']]
    tab=[]
    for l,r in rs[0].items():
        if l not in rs[1]:continue
        def seg(t):
            s=['']
            for j,w in enumerate(t.words):
                if j and t.cuts[j-1] not in ['.',',']:s.append('')
                s[-1]+=w if w and not re.search('cheai*n$',w) else '?'
            return s
        a,b=seg(r),seg(rs[1][l])
        if len(a)!=len(b):continue
        for j,(u,v) in enumerate(zip(a,b)):
            for x,y,n in SequenceMatcher(None,u,v,autojunk=False).get_matching_blocks():
                for run in u[x:x+n].split('?'):
                    if len(run)>=k:
                        tab.append((r.line,j,[run[i:i+k] for i in range(len(run)-k+1)]))
    seq=[];parts=[]
    for l,j,units in tab:
        parts.append((l,j,list(range(len(seq),len(seq)+len(units)))))
        seq.extend(units)
    def order(rank):
        rows=sorted(parts,key=lambda t:rank[t[0]])
        return [[i for l,j,ix in m for i in ix]for m in [rows,sorted(rows,key=lambda t:t[1]>0),sorted(rows,key=lambda t:t[1]==0)]]
    return np.array(seq),order
if __name__=="__main__":
    for k in [4,5,3]:
        a,f=cols('f8r',k);b,g=cols('f8v',k)
        s=np.int32(3*(a[:,None]==b))
        rng=np.random.default_rng(411)
        obs=np.arange(24)
        for flip in [False,True]:
            x,y,S=(f,g,s) if not flip else (g,f,s.T)
            orders=np.array([y(obs)]+[y(rng.permutation(obs))for i in range(499)])
            arr=np.array([score(np.ascontiguousarray(S[j]),orders.reshape(-1,orders.shape[-1])).reshape(500,3,2)[:,:,0] for j in x(obs)])
            best=arr.max(axis=(0,2))
            t=arr[1,:,0] if flip else arr[0,:,1]
            print(k,flip,len(a),len(b),'max',best[0],np.mean(best>=best[0]),'chosen',t[0],np.mean(t>=t[0]),'mean',round(t[1:].mean(),1),flush=True)
