"""Exact joint known-plaintext test, without a dictionary or a trained model."""
from itertools import combinations,product
import random
from core import *
LISTS={
 'signs':'pisces aries taurus gemini cancer leo virgo libra scorpio sagittarius',
 'months':'martius aprilis maius iunius iulius augustus september october november december',
 'notes':'mars aberil may jong iollet augst septebr octebre novebre decebre'}
def normalized(t):return t.lower().replace('j','i').replace('v','u')
def targets(kind):
    return [normalized(w) for w in LISTS[kind].split()]
def sequences(d,group,back,wrap=False):
    out=[]
    for dd in zodiac(d):
        entry=[]
        for a,s in dd.items():
            val=flat(units(s,group))[::(-1 if back else 1)]
            if wrap and d[a][0]=='Cc':
                # Superset of all substrings touching the seam of one revolution.
                val=val+val
            for m in re.finditer('[A-Za-z]+',val):
                entry.append((a,m.start()+1,m[0]))
        out.append(entry)
    return out
def candidates(src,target):
    n=len(target)
    out={}
    for address,base,seq in src:
        for i in range(len(seq)-n+1):
            s=seq[i:i+n]
            k=dict(zip(s,target))
            if ''.join(map(k.get,s))!=target:continue
            out.setdefault(tuple(sorted(k.items())),(address,base+i,s,target))
    return out
class Solver:
    """Vertices merge partial maps. An edge means their union is a function."""
    def __init__(self,D):
        self.D=D
        self.domain=[list(x) for x in D]
        self.full=[(1<<len(x))-1 for x in D]
        self.index=[]
        for vertices in self.domain:
            masks=defaultdict(int)
            for i,v in enumerate(vertices):
                for a,b in v:
                    masks[(a,b)]|=1<<i
                    masks[(a,None)]|=1<<i
            self.index.append(dict(masks))
        self.cache={}
    def allowed(self,i,v,j):
        ix=(i,v,j)
        if ix not in self.cache:
            mask=self.full[j]
            t=self.index[j]
            for a,b in self.domain[i][v]:
                mask&=~(t.get((a,None),0)^t.get((a,b),0))
            self.cache[ix]=mask
        return self.cache[ix]
    def solution(self,inds,weights=None):
        def dfs(mask):
            if not mask:return {}
            i=min(mask,key=lambda j:mask[j].bit_count()/(weights[j] if weights else 1))
            rest=mask.copy();v=rest.pop(i)
            while v:
                bit=v&-v
                v^=bit
                k=bit.bit_length()-1
                nxt={}
                for j,m in rest.items():
                    a=m&self.allowed(i,k,j)
                    if not a:break
                    nxt[j]=a
                else:
                    sol=dfs(nxt)
                    if sol is not None:
                        sol[i]=self.domain[i][k]
                        return sol
            return None
        return dfs({j:self.full[j] for j in inds})
    def survey(self):
        n=len(self.D)
        best={}; cores=[]; bysize=Counter()
        for size in range(1,n+1):
            for inds in combinations(range(n),size):
                if any(c.issubset(inds) for c in cores):continue
                res=self.solution(inds)
                if res is None:
                    cores.append(frozenset(inds));continue
                bysize[size]+=1
                if len(res)>len(best):best=res
        return best,cores,bysize
def keystr(key):return ' '.join(a+'='+b for a,b in sorted(key.items()))
def show(sol,D):
    key={}
    for i,k in sol.items():
        key.update(k)
    for i,k in sol.items():
        a,pos,s,t=D[i][k]
        assert ''.join(map(key.get,s))==t
    return key
def planted(sets,tar,seed):
    rng=random.Random(seed)
    alphabet=sorted(set(''.join(tar)))
    cipher=list('aodelyiskrtnchpgqmf')
    rng.shuffle(cipher)
    assert len(alphabet)<=len(cipher)
    enc=dict(zip(alphabet,cipher))
    seen=[]
    for col,w in enumerate(tar):
        j=rng.randrange(len(sets[col]));a,p,s=sets[col][j];i=rng.randint(0,len(s))
        s=s[:i]+''.join(map(enc.get,w))+s[i:]
        D=candidates([(a,p,s)],w)
        seen.append(D)
    sol=Solver(seen).solution(range(10))
    assert sol is not None
    key=show(sol,seen)
    return len(key),sum(key.get(x)==y for y,x in enc.items()),len(enc)
def run():
    total=[];witness=[];cores=[];control=[];single=[];by_size=[]
    for ed,g,b,group in product(FILES,[False,True],[False,True],LISTS):
        ctx=(ed,'joined' if g else 'simple','back' if b else 'forward',group)
        d=data(ed);sets=sequences(d,g,b);tar=targets(group)
        D=[candidates(x,y) for x,y in zip(sets,tar)]
        solver=Solver(D)
        sol,cs,count=solver.survey()
        key=show(sol,D)
        total.append((*ctx,len(sol),len(key),len(cs),min(map(len,cs),default=0),keystr(key)))
        by_size.append((*ctx,*(count[i] for i in range(1,11))))
        for i,z in enumerate(D):
            single.append((*ctx,SIGNS[i],tar[i],len(z)))
            if i in sol:
                witness.append((*ctx,SIGNS[i],*z[sol[i]]))
        for c in cs:
            cores.append((*ctx,len(c),' '.join(tar[i] for i in sorted(c)),' '.join(str(len(D[i])) for i in sorted(c))))
        w=sequences(d,g,b,True)
        wrap=Solver([candidates(x,y) for x,y in zip(w,tar)]).solution(range(10))
        total[-1]=(*total[-1],int(wrap is not None))
        control.append((*ctx,*planted(sets,tar,len(total)*903)))
        print(ctx,len(sol),min(map(len,cs),default=0),[len(x) for x in D],flush=True)
    pre='ed units direction list '
    write('keys.tsv',pre+'best_n key_size n_min_conflicts smallest key circular_solution',total)
    write('subsets.tsv',pre+' '.join('size'+str(i) for i in range(1,11)),by_size)
    write('planted.tsv',pre+'recovered_key_size same_generated assignments',control)
    write('witness.tsv',pre+'sign locus start cipher reading',witness)
    write('conflicts.tsv',pre+'size conflict available',cores)
    write('singles.tsv',pre+'sign target unique_maps',single)
if __name__=='__main__':run()
