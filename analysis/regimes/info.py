from common import *
from collections import defaultdict,Counter
from itertools import combinations
def bitvec(a):return int.from_bytes(np.packbits(a,bitorder='little').tobytes(),'little')
def rank(columns):
    piv={}
    for x in columns:
        while x:
            j=x.bit_length()
            if j not in piv:piv[j]=x;break
            x^=piv[j]
    return len(piv)
def poly(book,rows):
    seq={};features=[]
    for r in rows:
        h=seq.get(r['segment'],[])
        features.append([r['kind']=='D',r['lang']=='B',*[r['left'][-1]==c for c in 'ynrls'],r['pos']=='start',r['pos']=='end',len(r['base'])%2,len(r['left'])%2,*([0,0]+h)[-2:],len(h)>0,len(h)>1])
        seq[r['segment']]=h[-1:]+[int(r['bit'])]
    cells=Counter((tuple(v),int(r["bit"])) for v,r in zip(features,rows))
    keys=set(v for v,b in cells)
    misses=sum(min(cells[v,0],cells[v,1]) for v in keys)
    hits=sum((v[2] ^ (v[0] and v[5]))==int(r["bit"]) for v,r in zip(features,rows))
    limits.append([book,len(keys),misses,round(1-misses/len(rows),6),hits,round(hits/len(rows),6)])
    X=[bitvec(a) for a in np.array(features).T]
    y=bitvec([int(r['bit']) for r in rows]);allbits=(1<<len(rows))-1
    cols={allbits:'1'}
    names='D B y n r l s second final baseOdd leftOdd lag2 lag1 has1 has2'.split()
    for deg in (1,2,3):
        for terms in combinations(range(len(X)),deg):
            c=allbits
            for j in terms:c&=X[j]
            if c:cols.setdefault(c,'*'.join(names[j] for j in terms))
        wrong=0
        for f in range(4):
            test=bitvec([fold(r['quire'])==f for r in rows]);train=allbits^test
            err=y;chosen=[]
            for _ in range(12):
                c=min(cols,key=lambda v:((err^v)&train).bit_count())
                if ((err^c)&train).bit_count()>=(err&train).bit_count():break
                chosen.append(cols[c]);err^=c
            wrong+=(err&test).bit_count()
            rules.append([book,deg,f,' + '.join(chosen),test.bit_count(),(err&test).bit_count()])
        pol.append([book,deg,len(rows),len(cols),rank(cols),rank([*cols,y]),round(1-wrong/len(rows),6)])
def info(book,rows,k):
    g=[r for r in rows if r['kind']==k]
    for mode in ('page','position','base','strict'):
        groups=defaultdict(list)
        for i,r in enumerate(g):
            key=(r['page'],)
            if mode in ('position','strict'):key+=(r['pos'],len(r['left']),len(r['base']))
            if mode in ('base','strict'):key+=(r['base'],)
            groups[key].append(i)
        ys=np.array([int(r['bit']) for r in g]);ids={};labels=[];bins=defaultdict(list)
        def h(p):return 0 if p in (0,1) else -p*np.log2(p)-(1-p)*np.log2(1-p)
        h0=0;active=0
        for j,v in enumerate(groups.values()):
            a=ys[v];h0+=len(v)*h(a.mean())
            if min(a)==max(a) or len(set(g[i]['left'][-1] for i in v))<2:continue
            active+=len(v)
            bins[len(v)].append((a,[ids.setdefault((j,g[i]['left'][-1]),len(ids)) for i in v]))
        rng=np.random.default_rng(69)
        # Only variable groups with two or more last signs can contribute.
        delta=np.zeros(500)
        for size,v in bins.items():
            a=np.array([t[0] for t in v])
            delta+=sum(size*h(x.mean()) for x in a)
            codes=np.array([t[1] for t in v]).ravel()
            _,inv,c=np.unique(codes,return_inverse=True,return_counts=True)
            z=np.tile(a,(500,1,1))
            z[1:]=rng.permuted(z[1:],axis=2)
            for i,t in enumerate(z):
                m=np.bincount(inv,t.ravel())
                delta[i]-=np.sum(c*np.log2(c)-m*np.log2(np.maximum(1,m))-(c-m)*np.log2(np.maximum(1,c-m)))
        delta/=len(g)
        infos.append([book,k,mode,len(g),active,*np.round([h0/len(g),delta[0],delta[1:].mean(),delta[0]-delta[1:].mean(),np.mean(delta>=delta[0]-1e-10)],6)])
limits=[];pol=[];rules=[];infos=[]
for book in ('ZL','IT'):
    rows=load(book);poly(book,rows)
    for k in 'QD':info(book,rows,k)
save('poly','book degree n columns rank augmented accuracy',pol)
save('rules','book degree fold terms n errors',rules)
save('info','book kind control n active H CMI null excess p',infos)
save('limits','book profiles unavoidableErrors inSampleCeiling simpleHits simpleFraction',limits)
