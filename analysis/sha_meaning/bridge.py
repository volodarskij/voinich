"""Test same-page transfer of whole labels and ordered pairs of labels."""
import csv,math
from collections import defaultdict, Counter
from itertools import permutations, product, combinations
from functools import lru_cache
import numpy as np
from loci import BASE, corpus, paragraphs, single_labels, info, MODES, M1, table

N=49999
F=['literal','rare','adjacent','forward','reverse','same_run','run_forward']
PHOTOS={'bath':('Ln','Lt'),'plant':('Lf','Lc')}


def exact(mat):
    """Distribution of a diagonal total over all bijections of rows to columns."""
    n=len(mat)
    if n==0:return Counter({0:1})
    if np.all(mat==mat[0:1]) or np.all(mat==mat[:,0:1]):
        return Counter({int(np.trace(mat)):math.factorial(n)})
    @lru_cache(maxsize=None)
    def visit(available):
        if not available:return ((0,1),)
        i=n-available.bit_count()
        r=Counter();ls=available
        while ls:
            unit=ls&-ls
            delta=int(mat[i,unit.bit_length()-1])
            for s,k in visit(available^unit):r[s+delta]+=k
            ls^=unit
        return tuple(sorted(r.items()))
    out=Counter(dict(visit((1<<n)-1)))
    visit.cache_clear()
    assert sum(out.values())==math.factorial(n)
    return out


def combine(a,b):
    c=Counter()
    for i,k in a.items():
        for j,l in b.items():c[i+j]+=k*l
    return c


def constrained(mat,bins):
    dist=Counter({0:1});n=len(mat)
    assert sorted(j for b in bins for j in b)==list(range(n))
    for ids in bins:dist=combine(dist,exact(mat[np.ix_(ids,ids)]))
    return dist


def order_exact(edges):
    """Score = weighted number of matching directed edges after relabelling."""
    ids=sorted({i for a,b in edges for i in [a,b]})
    n=len(ids)
    assert n<=18
    w=np.array([[edges[i,j] for j in ids] for i in ids])
    @lru_cache(maxsize=None)
    def visit(placed):
        if placed==(1<<n)-1:return ((0,1),)
        r=Counter()
        for i in range(n):
            if (placed>>i)&1:continue
            val=sum(int(w[j,i]) for j in range(n) if (placed>>j)&1)
            for s,k in visit(placed|(1<<i)):r[s+val]+=k
        return tuple(sorted(r.items()))
    out=Counter(dict(visit(0)))
    visit.cache_clear()
    assert sum(out.values())==math.factorial(n)
    return out


def report(s,dist,mc=False):
    denom=sum(dist.values());num=sum(n for v,n in dist.items() if v>=s)
    mu=sum(v*n for v,n in dist.items())/denom
    return [int(s),round(mu,5),num,denom,round((num+int(mc))/(denom+int(mc)),8)]


def collect(mode,scope,first):
    texts=defaultdict(list)
    for p,a,k,ws,gaps in paragraphs(mode):
        texts[p].append((a,ws,gaps))
    labels=defaultdict(list)
    for p,key,k,w in single_labels(4,first):
        if k not in PHOTOS[scope] or p not in texts:continue
        labels[p].append((key,w))
    for p,ls in labels.items():
        assert len(set(t for a,t in ls))==len(ls)
        ls.sort(key=lambda t:int(t[0].split('.')[1]))
    return sorted(labels),labels,texts


def map_words(ls,q):
    lookup={w:i for i,(a,w) in enumerate(ls)}
    if q:
        for i,(a,w) in enumerate(ls):
            if w.startswith('o'):lookup.setdefault('q'+w,i)
    return lookup


def scan(ls,lines,q):
    lookup=map_words(ls,q)
    singles=Counter();both=[];hits=[]
    for a,ws,gaps in lines:
        for i,w in enumerate(ws):
            u=lookup.get(w)
            if u is None:continue
            singles[u]+=1;hits.append((a,i+1,w,u))
            for j in range(i+1,len(ws)):
                if not ws[j] or gaps[j]!='.':break
                v=lookup.get(ws[j])
                if v is not None and u!=v:both.append((a,i+1,j+1,w,ws[j],u,v))
    return singles,both,hits


def profile(pages,labels,texts,q):
    n=len(pages)
    mx=np.zeros((len(F),n,n),dtype=np.int32)
    singles=[];witness=[];weights=[]
    for i,p in enumerate(pages):
        ls=labels[p]
        data=[scan(ls,texts[x],q) for x in pages]
        counts=Counter(r for one,ps,hits in data for r in one)
        for j,(one,ps,hits) in enumerate(data):
            adj=[z for z in ps if z[2]==z[1]+1]
            f=sum(x[-2]<x[-1] for x in adj)
            mx[:,i,j]=[len(one),sum(counts[r]<=2 for r in one),len(adj),f,len(adj)-f,len(ps),sum(x[-2]<x[-1] for x in ps)]
            if i==j:
                for a,pos,w,r in hits:singles.append([p,ls[r][0],ls[r][1],a,pos,w,counts[r]])
                for a,l,r,w,z,u,v in ps:
                    witness.append([p,ls[u][0],ls[v][0],ls[u][1],ls[v][1],a,l,r,w,z,int(u<v),int(r==l+1)])
                weights.append([Counter((u,v) for *_,u,v in obs) for obs in (adj,ps)])
    return mx,singles,witness,weights


def shuffled_rows(ls,lines,q,category,rng,n=N):
    # Shuffle all readable positions of a line or retain the initial o/qo class.
    lookup=map_words(ls,q)
    result=np.zeros((n+1,3),np.int32)
    for a,ws,gaps in lines:
        vals=np.array([lookup.get(w,-1) for w in ws],np.int16)
        if len(set(vals[vals>=0]))<2:continue
        draw=np.broadcast_to(vals,(n+1,len(ws))).copy()
        pool=defaultdict(list)
        for i,w in enumerate(ws):
            if not w:continue
            group=('q' if w.startswith('qo') else 'o' if w.startswith('o') else 'other') if category else 'all'
            pool[group].append(i)
        for ids in pool.values():
            if len(ids)>1 and any(vals[j]>=0 for j in ids):
                draw[1:,ids]=vals[ids][np.argsort(rng.random((n,len(ids))),axis=1)]
        for j in range(1,len(ws)):
            if gaps[j]!='.':continue
            left=draw[:,j-1];right=draw[:,j]
            use=(left>=0)&(right>=0)&(left!=right)
            result[:,0]+=use;result[:,1]+=use&(left<right);result[:,2]+=use&(left>right)
    return result


def trials(mode,section,first,q,runs,singles,pairs,matrices,ranks):
    pages,labels,texts=collect(mode,section,first)
    name=[mode,section,first or 'any','q_or_bare' if q else 'bare']
    rng=np.random.default_rng(85541)
    full,seen,adj,weights=profile(pages,labels,texts,q)
    singles.extend([*name,*s] for s in seen)
    pairs.extend([*name,*s] for s in adj)
    sizes={p:sum(bool(w) for a,ws,g in texts[p] for w in ws) for p in pages}
    for i,p in enumerate(pages):
        for j,t in enumerate(pages):
            matrices.append([*name,p,t,len(labels[p]),sizes[t],info(p)['bifolio'],info(t)['bifolio'],*full[:,i,j]])
        for f,b in zip(F,full[:,i,:]):
            tie=int((b==b.max()).sum())
            ranks.append([*name,f,p,int(b[i]),int(b.max()),int((b>b[i]).sum())+1,tie,round(float(b[i]==b.max())/tie,6)])
    shuf={rule:[shuffled_rows(labels[p],texts[p],q,rule,rng) for p in pages] for rule in (0,1)}
    for sub in ['all','no84','noM1'] if section=='bath' else ['all']:
        use=[i for i,p in enumerate(pages) if sub=='all' or (p!='f84r' if sub=='no84' else p not in M1)]
        tag=[*name,sub,len(use),sum(len(labels[pages[i]]) for i in use)]
        mx=full[:,use,:][:,:,use].copy()
        if sub!='all':
            # Recompute rarity relative to the actual pages compared.
            mx[1]=profile([pages[i] for i in use],labels,texts,q)[0][1]
        bif=defaultdict(list)
        for j,i in enumerate(use):bif[info(pages[i])['bifolio']].append(j)
        order=sorted(range(len(use)),key=lambda j:(sizes[pages[use[j]]],j))
        groups=[order[i:i+2] for i in range(0,len(order),2)]
        if len(use)>10:
            index=np.argsort(rng.random((N,len(use))),axis=1)
        for f,b in zip(F,mx):
            obs=int(np.trace(b))
            if len(use)<=10:dist=exact(b)
            else:dist=Counter(map(int,b[np.arange(len(use)),index].sum(axis=1)))
            runs.append([*tag,'pages',f,*report(obs,dist,len(use)>10)])
            for rule,bins in [('bifolio',list(bif.values())),('length_pairs',groups)]:
                runs.append([*tag,rule,f,*report(obs,constrained(b,bins))])
        for j,f in enumerate(['forward','run_forward']):
            dist=Counter({0:1})
            for i in use:dist=combine(dist,order_exact(weights[i][j]))
            runs.append([*tag,'label_order',f,*report(int(np.trace(mx[F.index(f)])),dist)])
        for rule,ls in shuf.items():
            total=sum(ls[i] for i in use)
            assert np.array_equal(total[0],[np.trace(b) for b in mx[2:5]])
            for f,z in zip(F[2:5],total.T):
                runs.append([*tag,'line_starts' if rule else 'line',f,*report(z[0],Counter(map(int,z[1:])),True)])


def checks():
    g=np.random.default_rng(491)
    for k in range(1,8):
        v=g.integers(0,7,(k,k))
        assert exact(v)==Counter(int(v[np.arange(k),p].sum()) for p in permutations(range(k)))
        e=Counter({(i,j):int(v[i,j]) for i in range(k) for j in range(k) if i!=j})
        assert order_exact(e)==Counter(sum(e[x,y] for x,y in combinations(p,2)) for p in permutations(range(k)))
    ls=[('L.1','okedy'),('L.2','otedy')]
    lines=[('p.1',['okedy','otedy','okedy','','qotedy'],['','.','.',',','.',''])]
    one,ps,h=scan(ls,lines,True)
    assert len(ps)==2 and len(one)==2 and len(h)==4


def main():
    checks()
    runs=[];singles=[];pairs=[];matrices=[];ranks=[]
    for mode in MODES:
        for section in PHOTOS:
            for first in ('o',''):
                for q in (0,1):
                    trials(mode,section,first,q,runs,singles,pairs,matrices,ranks)
            print(mode,section,len(runs),flush=True)
    tag='mode section initial rule '
    table('bridge_test.tsv',tag+'subset pages labels null feature observed mean ge total tail',runs)
    table('bridge_hits.tsv',tag+'page label stem line slot actual sides',singles)
    table('bridge_pairs.tsv',tag+'page label1 label2 stem1 stem2 line i j actual1 actual2 forward consecutive',pairs)
    table('bridge_matrix.tsv',tag+'labels text_size_page n size source_sheet target_sheet '+' '.join(F),matrices)
    table('bridge_ranks.tsv',tag+'feature page same top rank tie_top credit',ranks)


if __name__=='__main__':main()
