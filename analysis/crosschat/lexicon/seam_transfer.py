from lex import *
from scipy.stats import rankdata
G=defaultdict(list)
for t in load(D/'seam.tsv'):
    if t['complete']=='1' and int(t['n'])>=4:G[t['line']].append(t)
@lru_cache(None)
def fit(ed,q):
    inside=Counter();across=Counter();prev=None
    for r in read(ed):
        if r.kind!='P0' or r.q==q:continue
        for a,b,cut in zip(r.words,r.words[1:],r.cuts):
            if a and b and cut=='.':inside[a[-1]+b[0]]+=1
        if prev and r.p==prev.p and not r.start and prev.words[-1] and r.words[0]:across[prev.words[-1][-1]+r.words[0][0]]+=1
        prev=r
    def probs(c):
        n=sum(c.values());a=Counter();b=Counter()
        for (u,v),k in c.items():a[u]+=k;b[v]+=k
        return lambda u,v:(c[u+v]+100*(a[u]+1)*(b[v]+1)/(n+20)**2)/(n+100)
    x,y=map(probs,(inside,across))
    return lambda u,v:np.log2(y(u,v)/x(u,v))
for ed in ['ZL','IT']:
    meta={r.name:r.q for r in read(ed)}
    out=[]
    for line,v in G.items():
        score=fit(ed,meta.get(line,'-'))
        for t in v:
            a,b=t['w'],t['u']
            t['score']=round(score(a[-1],b[0]),6) if a and b and re.fullmatch('[oeaydiklrtnqshcpfmg]+',a[-1]+b[0]) else 0
    for feature in ['box','dist','wrap','nom']:
        vals=[];null=np.zeros(19999);rng=np.random.default_rng(413);hits=0
        for line,v in G.items():
            if feature=='nom' and any(t['m']=='1' for t in v):continue
            val=np.array([float(t['box' if feature=='nom' else feature]) for t in v]);i=val.argmax()
            s=np.array([t['score']for t in v])
            ranks=(rankdata(s)-1)/(len(v)-1)
            vals.append(ranks[i]);null+=rng.choice(ranks,len(null))
            hits+=int(s[i]==max(s))/sum(s==max(s))
            if feature=='box':
                out.append(dict(line=line,n=len(v),actual=v[i]['id'],guess=v[s.argmax()]['id'],rank=round(ranks[i],4),before=v[i]['w'],after=v[i]['u']))
        print(ed,feature,len(vals),round(np.mean(vals),4),round(hits,2),(1+sum(null>=sum(vals)-1e-8))/20000)
    write(D/(ed+'_seam_transfer.tsv'),out)
