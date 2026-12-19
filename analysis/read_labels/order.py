"""Direction within labels, endpoint matching, and diagnostics for the two."""
from itertools import combinations, permutations, product
from common import np, group, read, rows, write, sheet, OLD

def index(c):
    return ord(c)-97

def training(book):
    # A query never trains on its own quire. Pairs never cross a drawing,
    # an uncertain gap, an undecidable group, the edge of a line or a label.
    byq = {r.q:np.zeros((26,26)) for r in book}
    plain = []
    for r in book:
        if r.kind != 'P0' or r.lang not in ('A','B'):
            continue
        for a,b,cut in zip(r.words,r.words[1:],r.cuts):
            if a and b and cut=='.':
                byq[r.q][index(a[-1]),index(b[0])] += 1
                plain.append((r.name,r.q,(a,b)))
    total = sum(byq.values())
    maps = {}
    for q,part in byq.items():
        tab = total-part+0.5
        maps[q]=np.log2(tab*tab.sum() / (tab.sum(1)[:,None]*tab.sum(0)[None,:]))
    return maps,plain

def join(a,b,M):
    return M[index(a[-1]),index(b[0])]

def score(ws,M):
    return sum(join(a,b,M) for a,b in zip(ws,ws[1:]))

def win(delta):
    return 0.5 if abs(delta)<1e-10 else float(delta>0)

def record(n,q,kind,ws,maps):
    fw,bw = (score(v, maps[q]) for v in (ws,ws[::-1]))
    return (n,sheet(n),kind,' '.join(ws),fw,bw,win(fw-bw),win(len(ws[0])-len(ws[-1])))

def block_tail(recs):
    # Exact independent flips of whole bifolia, dynamic programming for many.
    dist = {0:1}
    units = sorted(group(recs,lambda r:r[1]).items())
    d0 = 0
    for _,g in units:
        d = sum(round(r[6]*2)-1 for r in g)
        d0 += d
        alt = {}
        for v,count in dist.items():
            for z in [v-d,v+d]:
                alt[z] = alt.get(z,0)+count
        dist=alt
    return sum(k for v,k in dist.items() if v>=d0)/sum(dist.values())

def summary(label, data):
    return [label,len(data),len(set(r[1] for r in data)),*(sum(d[6]==v for d in data) for v in (1,0,.5)),
            np.mean([r[6] for r in data]),block_tail(data),np.mean([r[7] for r in data])]

def suitable(book):
    return {r.name:r for r in book if r.kind.startswith('L') and len(r.words)>=2
            and all(r.words) and set(r.cuts)=={'.'}}

def single_neighbours(book,maps):
    labels = {r.name:r for r in book if r.kind=='Lz' and all(r.words) and len(r.words)==1 and ',' not in r.raw}
    result=[]
    for ring,g in group(rows(OLD/'stars_scores.tsv'), lambda r:r['ring']).items():
        seq=[labels.get(r['address']) for r in sorted(g,key=lambda r:int(r['position']))]
        for a,b in zip(seq,seq[1:]):
            if a and b:
                result.append(record(a.name,a.q,'Lz+Lz',a.words+b.words,maps))
    return result

def pairing(label,data,maps,rng):
    # Scores depend on boundary characters only. We condition on both
    # marginals by permuting the second word among two-part labels.
    sets=group([r for r in data if len(r.words)==2],lambda r:(r.p,r.kind))
    samples, examples, details=[],[],[]
    exact=True
    obs=0.
    m=0
    for (p,kind),g in sets.items():
        n=len(g)
        if n<2:
            continue
        m+=n
        mat=np.array([[join(a.words[0],b.words[1],maps[a.q]) for b in g] for a in g])
        obs+=mat.trace()
        details.append((label,p,kind,n,mat.trace(),n*mat.mean(),mat.trace()-n*mat.mean()))
        for i,j in combinations(range(n),2):
            di = mat[i,i]+mat[j,j]-mat[i,j]-mat[j,i]
            examples.append([label,g[i].name,g[j].name,' '.join(g[i].words),' '.join(g[j].words),di,win(di)])
        samples.append(mat)
    if not samples: raise RuntimeError(label)
    import math
    nperm=math.prod(math.factorial(len(mat)) for mat in samples)
    if nperm<=20000:
        dist=np.zeros(1)
        for mat in samples:
            ii=np.arange(len(mat))
            vals = [mat[ii,perm].sum() for perm in permutations(ii)]
            dist = (dist[:,None]+np.array(vals)).ravel()
    else:
        exact=False
        dist = np.zeros(20000)
        dist[0]=obs
        for mat in samples:
            ii=np.arange(len(mat))
            order=rng.permuted(np.broadcast_to(ii,(len(dist)-1,len(mat))),axis=1)
            dist[1:]+=mat[ii,order].sum(1)
    return ([label,len(samples),m,len(examples),*(sum(x[-1]==a for x in examples) for a in (1,0,.5)),
             np.mean([x[-1] for x in examples]),obs,sum(len(mat)*mat.mean() for mat in samples),
             exact,len(dist),np.mean(dist>=obs-1e-9)],examples,details)

def main():
    books={x:read(x) for x in ('ZL','IT')}
    train={x:training(b) for x,b in books.items()}
    kept={x:suitable(b) for x,b in books.items()}
    z,i=kept.values()
    aligned=[a for a,r in z.items() if a in i and r.kind==i[a].kind and r.cuts==i[a].cuts]
    exact=[a for a in aligned if z[a].words==i[a].words]
    results=[]; pred=[]; effect=[]; pairs=[]; panel=[]; split=[]
    rng=np.random.default_rng(41309)
    for name in ['strict','strict_IT','ZL','IT','aligned_ZL','aligned_IT']:
        x='IT' if name.endswith('IT') else 'ZL'
        bank=kept[x]
        use=[bank[a] for a in (exact if name.startswith('strict') else aligned if name.startswith('aligned') else bank)]
        M=train[x][0]
        rec=[record(r.name,r.q,r.kind,r.words,M) for r in use]
        results.append(summary(name,rec))
        pred.extend([[name,*r] for r in rec])
        for attr,key in [('sheet',lambda r:r[1]),('kind',lambda r:r[2])]:
            for val,subset in sorted(group(rec,key).items()):
                split.append([name,attr,*summary(val,subset)])
        result,details,groups=pairing(name,use,M,rng)
        effect.append(result);pairs.extend(details);panel.extend(groups)
    for x,(M,p) in train.items():
        results.append(summary('P0_'+x,[record(n,q,'P0',ws,M) for n,q,ws in p]))
        results.append(summary('Lz_next_'+x,single_neighbours(books[x],M)))
    fields='subset n bifolia right wrong tie accuracy p_block longer_first'
    write('direction.tsv',fields,results)
    write('by_group.tsv','mode by '+fields,split)
    write('orders.tsv','sample id sheet kind text forward reverse right longer_first',pred)
    write('matching.tsv','sample sets n pairs right wrong tie accuracy observed expected exact draws p',effect)
    write('swaps.tsv','sample first second text1 text2 advantage right',pairs)
    write('by_panel.tsv','sample panel kind n observed expected excess',panel)

if __name__=='__main__':main()
