from lex import *
from scipy.stats import poisson_binom
def run(ed,j):
    groups=defaultdict(list);out=[]
    for r in read(ed,join=j):
        if len(r.words[-1])<2:continue
        w=[x for x in r.words if len(x)>1]
        if len(w)<2:continue
        tag=r.kind if r.kind in ['P0','Cc'] else r.kind[0]
        groups[tag].append(w)
        if tag!='P0':out.append(dict(line=r.name,kind=r.kind,first=w[0],last=w[-1],n=len(w),ms=' '.join(x for x in w if x.endswith('m')),raw=r.raw))
    write(D/(ed+('_join'if j else '')+'_loci.tsv'),out)
    stats=[]
    for tag in ['P0','P','L','R','Cc']:
        G=groups[tag]
        for c in sorted(set(w[-1] for v in G for w in v))+['fake']:
            probs=[];k=0
            for i,v in enumerate(G):
                y=[u.endswith(c if c!='fake'else 'm') for u in v]
                if c=='fake' and i%10==0:y[-1]=True
                probs.append(sum(y)/len(y));k+=y[-1]
            p=poisson_binom.sf(k-1,np.array(probs))
            stats.append(dict(kind=tag,c=c,n=len(G),obs=k,exp=round(sum(probs),4),p=round(max(0,p),8)))
            if c=='m' or p<.003 and c!='fake':print(ed,j,tag,len(G),c,k,round(sum(probs),2),round(p,6))
    write(D/(ed+('_join'if j else '')+'_loci_test.tsv'),stats)
for ed,j in [('ZL',False),('IT',False),('ZL',True)]:run(ed,j)
