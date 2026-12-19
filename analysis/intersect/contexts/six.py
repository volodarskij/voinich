"""Simultaneous gaps of six consecutive words; uses no internal evidence."""
from run import records, fit, score_rank, credit, write, B
from collections import defaultdict
import numpy as np
from itertools import product

class Chain:
    def __init__(self,v,L,R):
        chars=sorted({w[0] for w in v}|{w[-1] for w in v})
        ids={c:i for i,c in enumerate(chars)}
        self.n=len(chars)
        self.a=np.array([ids[w[0]] for w in v])
        self.b=np.array([ids[w[-1]] for w in v])
        self.cells=self.a*self.n+self.b
        self.T=np.zeros((self.n,self.n))
        for i,l in enumerate(chars):
            end=np.flatnonzero(self.b==i)
            if not len(end):continue
            for j,r in enumerate(chars):
                start=np.flatnonzero(self.a==j)
                if len(start):
                    self.T[i,j]=np.sqrt(L[l][start[0]]*R[r][end[0]])
        self.L=L
        self.R=R

    def solve(self,emissions,left,right):
        # emissions depend on a candidate's own identity. Messages between
        # positions depend only on the last and first characters of each pair.
        a,b,T=self.a,self.b,self.T
        n=self.n
        e=list(emissions)
        e[0]=e[0]*self.L[left]
        e[-1]=e[-1]*self.R[right]
        mats=[np.bincount(self.cells,weights=s,minlength=n*n).reshape(n,n) for s in e]
        forward=[np.ones(n)]
        for m in mats[:-1]:forward.append(forward[-1]@m@T)
        back=[np.ones(n)]
        for m in mats[:0:-1]:back.append(T@m@back[-1])
        marg=[f[a]*s*g[b] for s,f,g in zip(e,forward,back[::-1])]
        # Exact max-product path. Missing end categories never receive mass.
        best=[e[0]]
        for s in e[1:]:
            grouped=np.zeros(n)
            np.maximum.at(grouped,b,best[-1])
            best.append(s*np.max(grouped[:,None]*T,axis=0)[a])
        path=[int(np.argmax(best[-1]))]
        for s in best[-2::-1]:
            path.append(int(np.argmax(s*T[b,a[path[-1]]])))
        return e,marg,path[::-1]

def check():
    v=['ab','ac','ba','ca','cc']
    L={c:np.array([j+ord(w[0])-95 for w in v]) for j,c in enumerate('abc')}
    R={c:np.array([2*j+ord(w[-1])-96 for w in v]) for j,c in enumerate('abc')}
    x=Chain(v,L,R)
    e=np.random.default_rng(42).random((6,len(v)))
    ends,pred,path=x.solve(e,'c','b')
    raw=np.zeros(e.shape)
    best=(0,())
    for inds in product(range(len(v)),repeat=len(e)):
        score=L['c'][inds[0]]*R['b'][inds[-1]]
        for i,j in enumerate(inds):
            score*=e[i,j]
            if i:
                k=inds[i-1]
                score*=np.sqrt(L[v[k][-1]][j]*R[v[j][0]][k])
        for i,j in enumerate(inds):raw[i,j]+=score
        best=max(best,(score,inds))
    np.testing.assert_allclose(pred,raw,rtol=1e-12)
    assert best[1]==tuple(path)

def windows(test):
    lines=defaultdict(list)
    for r in test:
        if r.valid and r.left and r.right: lines[r.line].append(r)
    for group in lines.values():
        for i in range(len(group)-5):
            if group[i+5].number==group[i].number+5:
                yield group[i:i+6]

methods=('freq','PC','ends','all')
ks=(1,5,20)
def score(train,test):
    v,ids,f,br,L,R,P,*_=fit(train)
    local=defaultdict(list)
    for r in test:
        if r.word in ids:local[r.page,1-r.parity].append(ids[r.word])
    chain=Chain(v,L,R)
    weight={}
    for group in windows(test):
        r=group[0]
        if (key:=(r.page,r.parity)) not in weight:
            z=np.bincount(local[key],minlength=len(v))
            weight[key]=(z+100*f)/(z.sum()+100)
        pc=[weight[key]*P[row.pos] for row in group]
        left,right=r.left[-1],group[-1].right[0]
        outer,marg,path=chain.solve(pc,left,right)
        truth=[ids.get(row.word,-1) for row in group]
        ranks=[[br[i] for i in truth]]+[[score_rank(s,i) for s,i in zip(z,truth)] for z in (pc,outer,marg)]
        hits=[sum(credit(rank,k) for rank in series) for k in ks for series in ranks]
        yield [r.q,r.page,r.line,r.number,r.left,group[-1].right,' '.join(h.word for h in group),
               ' '.join(v[j] for j in path),sum(t>=0 for t in truth),sum(j==t for j,t in zip(path,truth)),
               int(path==truth),*[u for rank in ranks[-1] for u in rank],*hits]

def main():
    check()
    names=['quire','page','line','start','left','right','answer','viterbi','known','correct','exact']
    names += [str(j)+'_'+s for j in range(1,7) for s in ['low','high']]
    hits=[m+'_'+str(k) for k in ks for m in methods]
    sumrows=[['mode','set','windows','n_slots','n_known','n_exact','viterbi_slots',*hits]]
    for mode in ('ZL','IT','ZL+'):
        rec=list(records(mode))
        qs=sorted(set(r.q for r in rec))
        rows=[]
        for q in qs:
            rows.extend(score([r for r in rec if r.q!=q],[r for r in rec if r.q==q]))
        write('windows_'+mode+'.tsv',[names+hits,*rows])
        for tag in ('all','outside_MT',*qs):
            subset=[a for a in rows if tag=='all' or tag=='outside_MT' and a[0] not in ('M','T') or a[0]==tag]
            n=len(subset)*6
            if not n:continue
            sums=np.array([row[8:] for row in subset]).sum(axis=0)
            sumrows.append([mode,tag,len(subset),n,int(sums[0]),int(sums[2]),round(sums[1]/n,7),
                            *np.round(sums[-len(hits):]/n,7)])
            if tag=='all':print(sumrows[-1],flush=True)
        write('six.tsv',sumrows)

if __name__=='__main__':main()
