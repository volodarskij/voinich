from cross_state import *

def compare(book):
    words=collect(book)
    pairs=[]
    summary=[]
    matched=[]
    rng=np.random.default_rng(42)
    for x,y in product(letters,repeat=2):
        if x==y:continue
        obs=[]
        for r,s in zip(words,words[1:]):
            if r['seg']!=s['seg'] or x not in r['marks'] or y not in s['marks']:continue
            u,a=r['marks'][x];v,b=s['marks'][y]
            obs.append(dict(source=x,target=y,page=r['page'],first=r['loc'],second=s['loc'],left=u,right=v,a=a,b=b,opening=r['opening']))
        for cols in [('page','left'),('page','left','right'),('page','left','right','opening')]:
            g=defaultdict(list)
            for t in obs:g[tuple(t[k] for k in cols)].append(t)
            pages=defaultdict(lambda:np.zeros(3))
            null=np.zeros(4999)
            n=0;groups=0;inform=0
            for key,rs in g.items():
                m=len(rs);z=sum(t['a'] for t in rs);b=sum(t['b'] for t in rs)
                if z==0 or z==m:continue
                both=sum(t['a']*t['b'] for t in rs)
                if len(cols)==3:matched.extend(rs)
                n+=m;groups+=1;inform+=int(0<b<m)
                weight=z*(m-z)/m
                pages[key[0]]+=weight*np.array([1,(b-both)/(m-z),both/z])
                null+=rng.hypergeometric(b,m-b,z,size=len(null))-z*b/m
            if not n:continue
            arr=np.array(list(pages.values()))
            total=arr.sum(0)
            res=rng.multinomial(len(arr),np.full(len(arr),1/len(arr)),size=4999)@arr
            lo,hi=np.quantile((res[:,2]-res[:,1])/res[:,0],[.025,.975])
            p=(1+sum(abs(null)>=abs(total[2]-total[1])-1e-10))/5000
            summary.append(dict(source=x,target=y,match='+'.join(cols),N=n,groups=groups,informative=inform,pages=len(arr),
                rate0=total[1]/total[0],rate1=total[2]/total[0],diff=(total[2]-total[1])/total[0],low=lo,high=hi,p=p,adjusted=min(1.,36*p)))
    write(D/f'{book}-adjacent-check.tsv',summary)
    write(D/f'{book}-adjacent-pairs.tsv',matched)
if __name__=='__main__':
    for b in ('ZL','IT'):compare(b)
