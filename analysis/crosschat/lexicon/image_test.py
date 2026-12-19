from lex import *
from itertools import combinations
T=D.parents[1]/'stage38/theme'
main=load(T/'list.tsv')
outside=[r for r in load(T/'forecast.tsv') if r['book']=='ZL' and r['f']=='heads']
items=main+outside
pages=[r['p']for r in items];N=len(main);M=len(items)
assert len(set(pages))==M
sheet=np.array([r['sheet']for r in items]);q=np.array([s[0]for s in sheet])
annotations=[{r['id']:r for r in load(T/a/'labels.tsv')} for a in ('observer','second','outside')]
def labels(key):
    vals=[]
    for i,r in enumerate(items):
        v={a[r['id']][key] for a in (annotations[:2] if i<N else annotations[2:])}
        vals.append(int(next(iter(v))) if len(v)==1 and '?' not in v else -1)
    return np.array(vals)
data=defaultdict(list);text=defaultdict(list)
for r in load(D/'decay.tsv'):data[r['page']].append(r)
for r in read('ZL'):
    if r.kind=='P0':text[r.p].append(r)
def features(p,mode):
    c=Counter();series=[]
    for i,t in enumerate(data[p]):
        if t['g1']!='row':series=[]
        z=int(t['k'])-float(t['allpast'])
        series.append(z)
        if mode in ('res','seq'):
            for n in range(1,min(3,len(series))+1):c[str(n)]+=np.prod(series[-n:])
        if mode in ('res','maskres'):c[t['mask']]+=z
        if mode=='raw':c[t['mask'].replace('_','k' if t['k']=='1' else 't')]=1
        if mode=='mask':c[t['mask']]=1
    for r in text[p]:
        for i,w in enumerate(r.words):
            if not w:continue
            if mode=='all' or mode=='other' and not re.search('[kt]',w) or mode=='inside' and 0<i<len(r.words)-1 or mode=='edge' and i in (0,len(r.words)-1):c[w]=1
            if mode=='neutral':c[re.sub('[kt]','_',w)]=1
            if mode=='minus4' and w not in ('dain','dal','s','dam'):c[w]=1
            if mode=='only4' and w in ('dain','dal','s','dam'):c[w]=1
    return c
def kernel(mode,y):
    if mode=='fake':X=y[:,None].astype(float)
    else:
        vs=[features(p,mode) for p in pages];ids=sorted(set().union(*vs))
        X=np.array([[v[u]for u in ids] for v in vs],float)
        X/=np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-8)
    K=X@X.T
    K[q[:,None]==q[None,:]]=0;K[:,N:]=0
    return K
def evaluate(y,key,modes,n=4999):
    rng=np.random.default_rng(515)
    Y=np.tile(y,(n+1,1))
    groups=[]
    for s in sorted(set(sheet)):
        g=np.where((sheet==s)&(y>=0))[0]
        if len(set(y[g]))<2:continue
        groups.append(g)
        Y[1:,g]=rng.permuted(Y[1:,g],axis=1)
    train=np.zeros_like(Y,float);pairs=[];weights=[]
    for g in groups:
        train[:,g]=(Y[:,g]-Y[:,g].mean(1,keepdims=True))/len(g)
        ab=list(combinations(g,2));pairs+=ab
        weights.extend([1/sum(y[i]!=y[j] for i,j in ab)]*len(ab))
    i,j=np.array(pairs).T;sign=np.sign(Y[:,i]-Y[:,j])
    for mode in modes:
        K=kernel(mode,y);scores=train@K.T
        hit=sign*np.sign(np.round(scores[:,i]-scores[:,j],10))*np.array(weights)
        result=[]
        for sel in (i<N,i>=N):
            count=len(set(sheet[i[sel]]))
            if count:
                acc=.5+.5*hit[:,sel].sum(1)/count
                result.extend([count,round(acc[0],4),round(sum(acc>=acc[0]-1e-10)/len(acc),4)])
        print(key,mode,*result)
        if key=='heads':
            for k in range(M):pred[k][mode]=round(scores[0,k],6)
if __name__=='__main__':
    y=labels('heads')
    pred=[dict(p=p,sheet=sheet[i],heads=y[i],n=len(data[p]))for i,p in enumerate(pages)]
    print(N,M-N,'no points',sum(not data[p] for p in pages))
    evaluate(y,'heads',['res','seq','maskres','raw','mask','all','neutral','other','inside','edge','minus4','only4','fake'])
    for key in ['root','sides','blue','red']:evaluate(labels(key),key,['res','seq','all'])
    write(D/'image_predictions.tsv',pred)
