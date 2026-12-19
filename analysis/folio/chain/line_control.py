from line_seed import *

def check(b):
    rows=collect(b)
    rng=np.random.default_rng(42)
    out=[]
    pages=[]
    for f in families:
        a=[r for r in rows if r['f']==f]
        for name in ['opening','late','seed']:
            groups=defaultdict(list)
            for r in a:
                if name=='late' and r['rank']==1:continue
                if name=='seed' and (not r['intervened'] or r['seed']=='?'):continue
                z=dict(opening=r['opening'],late=int(r['rank']>=7),seed=r['seed'])[name]
                k=(r['line'].split('.')[0],r['form'],r['previous'],r['opening'] if name=='seed' else None)
                groups[k].append((z,r['z']))
            # Conditional association, fixed group margins. Permute via hypergeometric.
            delta=weight=0
            null=np.zeros(4999)
            N=0
            bypage=Counter()
            for key,g in groups.items():
                n=len(g)
                t=sum(x for x,y in g)
                m=sum(y for x,y in g)
                if not 0<t<n:continue
                N+=n
                weight+=t*(n-t)/n
                effect=sum(x*y for x,y in g)-t*m/n
                delta+=effect
                bypage[key[0]]+=effect
                null+=rng.hypergeometric(m,n-m,t,len(null))-t*m/n
            for page,value in bypage.items():
                pages.append(dict(stream=f,test=name,page=page,score=value))
            p=(1+sum(abs(null)>=abs(delta)-1e-10))/5000
            out.append(dict(stream=f,test=name,N=N,difference=delta/weight if weight else '',p=p,adjusted=min(1,p*9)))
    write(D/f'{b}-line-pages.tsv',pages)
    write(D/f'{b}-line-control.tsv',out)
if __name__=='__main__':
    for b in FILES:check(b)
