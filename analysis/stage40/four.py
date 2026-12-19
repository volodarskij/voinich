"""Common four-symbol permutation test. In each pair a is observed away from y, b after y."""
from binary import *
codes=['ok','ot','qok','qot']
perms=np.array(list(itertools.permutations(range(4))))
def index(t):return 2*t.bit+int(t.stem[1]=='t')
def make(u,mode):
    groups=groupby(u,lambda t:(t.p,t.stem[2:],t.key if mode!='loose' else ''))
    pairs=[];used=set()
    for k,v in sorted(groups.items()):
        best=[]
        for a in v:
            if a.pred:continue
            for b in v:
                if not b.pred or a.line==b.line:continue
                best.append((abs(a.line-b.line),a.line,a.i,b.line,b.i,a,b))
        for *_,a,b in sorted(best):
            if mode=='row':pos={(z.p,z.line) for z in (a,b)}
            else:pos={(z.p,z.line,j) for z in (a,b) for j in (z.i,z.i+1)}
            if pos & used:continue
            pairs.append((a,b));used.update(pos)
            if mode in ('one','row'):break
    return pairs
def scores(data,flips,groups):
    # Max of absolute studentised contrasts, joint test of global effects and local shifts.
    V=np.eye(4,dtype=np.float32)[data]
    D=V[:,0]-V[:,1]
    mx=np.zeros(len(flips))
    for ids in [np.arange(len(data)),*groups]:
        d=D[ids];std=np.sqrt((d*d).sum(axis=0)).clip(1)
        vals=flips[:,ids]@d
        np.maximum(mx,(np.abs(vals)/std).max(axis=1),out=mx)
    return mx
def test(pairs,reps=9999,seed=4093):
    data=np.array([(index(a),index(b)) for a,b in pairs],int)
    names=np.array([a.sheet for a,b in pairs])
    groups=[np.where(names==s)[0] for s in sorted(set(names))]
    rng=np.random.default_rng(seed)
    flips=(2*rng.integers(2,size=(reps+1,len(data)),dtype=np.int8)-1).astype(np.float32)
    flips[0]=1
    out=[]
    for perm in perms:
        mat=np.column_stack([data[:,0],perm[data[:,1]]])
        m=scores(mat,flips,groups)
        out.append(dict(perm=''.join(map(str,perm)),n=len(data),z=round(float(m[0]),5),p=np.mean(m>=m[0]-1.e-6)))
    return sorted(out,key=lambda a:-a['p'])
if __name__=='__main__':
    out=[];reg=[]
    for view in ['ZL','IT','join','agree']:
        f,a,u=next(data(view))
        for mode in ('one','row','more','loose'):
            pairs=make(u,mode)
            reg.extend(dict(view=view,mode=mode,sheet=a.sheet,a=a.where,b=b.where,words0=a.left+'.'+a.word,words1=b.left+'.'+b.word,ai=index(a),bi=index(b)) for a,b in pairs)
            result=test(pairs)
            out.extend(dict(view=view,mode=mode,**t) for t in result)
            print(view,mode,result[0],*(f'{z["perm"]}={z["p"]}' for z in result if z['perm'] in ['0123','2301']))
    write(B/'four.tsv',out);write(B/'pairs.tsv',reg)
