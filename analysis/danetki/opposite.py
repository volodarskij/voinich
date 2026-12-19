"""Registered tests S1–S3, preserving each line's inventory."""
from common import *
from itertools import chain
import sys
def one(a,b):
    if min(len(a),len(b))<4 or abs(len(a)-len(b))>1:return False
    if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
    if len(a)>len(b):a,b=b,a
    return any(b[:j]+b[j+1:]==a for j in range(len(b)))

def parts(d,M=None,col=3):
    lines,glyphs=index(d)
    words=defaultdict(list); marks=defaultdict(list)
    for i,inds in lines.items():
        for k in inds[1:-1]:
            w=d['words'][k]
            if w[8] and good(w[col]):
                X,Y=xy(d,*point(w[8]),M)
                words[i,len(w[col])].append((X,Y,w[col],w[0]))
            for j,g in enumerate(glyphs[k]):
                if g[3]!='T1' or not g[2] or not good(g[1]):continue
                X,Y=xy(d,point(g[2])[0],g[2][3],M)
                marks[i,role(j,len(glyphs[k]))].append((X,Y,tall(g[1]),w[0]+'.'+str(j)))
    return words,marks

def pairs(R,V,dx,dy):
    bins=defaultdict(list)
    for t in chain.from_iterable(R.values()):
        bins[int(t[0]//dx),int(t[1]//dy)].append(t)
    for G in V.values():
        hits=[]
        for x,y,*_ in G:
            ax,ay=int(x//dx),int(y//dy)
            hits.append([t for i in range(ax-1,ax+2) for j in range(ay-1,ay+2)
                    for t in bins.get((i,j),()) if abs(x-t[0])<=dx and abs(y-t[1])<=dy])
        yield G,hits

class Acc:
    def __init__(self,seed):
        self.rng=np.random.default_rng(seed)
        self.null=np.zeros(N,'int32')
        self.obs=self.n=self.fixed=0
        self.valid=[]
    def add(self,Z,n):
        obs=int(Z.trace()); self.obs+=obs; self.n+=n
        k=len(Z)
        if k<2 or np.all(Z-Z[:1]==Z[:,:1]-Z[0,0]):
            self.null+=obs; self.fixed+=obs
        else:
            self.valid.append(Z)
            self.null+=Z[np.arange(k),self.rng.random((N,k)).argsort(axis=1)].sum(axis=1,dtype='int32')
        return obs
    def result(self,name,alpha):
        return dict(**score(name,self.obs,self.null,n=self.n,alpha=alpha),fixed=self.fixed,informative=len(self.valid))

def run(src='refined.tsv',col=3,write=False):
    a,b,c=[Acc(60257+s) for s in range(3)]
    details=[]; byleaf=[]; example=[]; contexts=[]
    for n,r,v,M in maps(src):
        R,H=parts(r,None,col); V,J=parts(v,M,col)
        base=[t.obs for t in [a,b,c]]
        expected=[t.null.mean() for t in [a,b,c]]
        for G,hits in pairs(R,V,100,50):
            k=len(G); ex=np.zeros((k,k),'int16'); near=ex.copy()
            samelen=[]
            for i,tt in enumerate(hits):
                for x,y,s,nam in tt:
                    for j,(_,_,u,_) in enumerate(G):
                        if s==u:ex[i,j]+=1
                        elif one(s,u):near[i,j]+=1
                    if s==G[i][2]:
                        details.append(dict(leaf=n,recto=nam,verso=G[i][3],word=s,
                                            dx=round(G[i][0]-x,1),dy=round(G[i][1]-y,1)))
                samelen.append([u[2] for u in tt if len(u[2])==len(G[i][2])])
            a.add(ex,sum(map(len,hits)))
            b.add(near,sum(sum(min(len(t[2]),len(G[i][2]))>=4 for t in tt) for i,tt in enumerate(hits)))
            if k>1:contexts.append((G,samelen,ex))
        for G,hits in pairs(H,J,36,36):
            if not any(hits):continue
            cnt=np.array([sum(t[2] for t in row) for row in hits])
            flags=np.array([t[2] for t in G])
            c.add(np.outer(cnt,flags),sum(map(len,hits)))
        result=dict(leaf=n,quire=r['quire'],bifolio=r['bifolio'])
        for i,t in enumerate([a,b,c]):
            result['S'+str(i+1)]=t.obs-base[i]
            result['E'+str(i+1)]=round(t.null.mean()-expected[i],4)
        byleaf.append(result)
        if n==115:
            for d,wn,m in [(r,'f115r.15.w9',None),(v,'f115v.15.w3',M)]:
                w=next(u for u in d['words'] if u[0]==wn)
                x,y=point(w[8]);xx,yy=xy(d,x,y,m)
                example.append(dict(id=wn,EVA=w[3],native_x=x,native_y=y,reg_x=round(xx,1),reg_y=round(yy,1)))
    out=[dict(reg=src,version=['ZL','IT'][col-3],**z.result('S'+str(i+1),.01 if i==0 else CUT)) for i,z in enumerate([a,b,c])]
    if write:
        save(B/'S1_hits.tsv',details);save(B/'S_by_leaf.tsv',byleaf);save(B/'S1_example.tsv',example)
        calibration(contexts,a)
    print(out,flush=True)
    return out

def calibration(groups,acc):
    # Plant exact copies in movable spots with at least one recto source of
    # equal length. Keep all deformed lines in the randomisation distribution.
    rng=np.random.default_rng(7441684); pools=[]
    for G,targets,Z in groups:
        for i,opts in enumerate(targets):
            if opts:
                pools.append((i,Z,np.array([[tt.count(op) for tt in targets] for op in opts],dtype=int)))
    res=[]
    # Simulate random unplanted inventories. Re-shuffle the affected
    # words after planting to determine a new threshold for each fake book.
    eligible=[(G,t,Z) for G,t,Z in groups if any(t)]
    trials=400; nperm=499
    for rate in [0,.001,.002,.005,.01]:
        count=round(sum(len(G) for G,t,Z in groups)*rate)
        selected=defaultdict(list)
        for rep in range(trials):
            used=set()
            while len(used)<count:
                ii,Z,opts=pools[rng.integers(len(pools))]
                if id(Z) in used:continue
                used.add(id(Z))
                selected[id(Z)].append((rep,ii,opts[rng.integers(len(opts))]))
        draw=np.full((trials,nperm+1),acc.fixed,dtype='int32')
        dynamic={id(Z) for Z in acc.valid}
        for G,targets,Z in eligible:
            k=len(Z); key=id(Z)
            if key not in dynamic and key not in selected:continue
            if key in dynamic:
                rr=rng.random((2048,k)).argsort(axis=1)
                vals=Z[np.arange(k),rr].sum(axis=1,dtype='int32')
                original=rng.choice(vals,size=draw.shape)
                draw+=original
            if key not in selected:continue
            picks=selected[key]; ii=np.array([q[0] for q in picks]); slots=np.array([q[1] for q in picks])
            replacement=np.array([q[2] for q in picks]); m=len(picks); rows=np.arange(m)
            perm=rng.random((m,k)).argsort(axis=1)
            T=Z[np.arange(k)[:,None],perm[:,None,:]]
            T[rows,:,slots]=replacement
            sh=rng.random((m,nperm+1,k)).argsort(axis=2)
            sh[:,0,:]=np.arange(k)
            fresh=T[rows[:,None,None],np.arange(k),sh].sum(-1)
            draw[ii]+=fresh-(original[ii] if key in dynamic else Z.trace())
        p=(1+(draw[:,1:]>=draw[:,:1]).sum(1))/(nperm+1)
        res.append(dict(rate=rate,count=count,movable=sum(len(G) for G,t,Z in groups),eligible=len(pools),
                        trials=trials,detected=int((p<=.01).sum()),power=(p<=.01).mean()))
    save(B/'S1_power.tsv',res)

if __name__=='__main__':
    out=run(write=True)+run(col=4)+run('registration.tsv')
    save(B/'opposite.tsv',out)
