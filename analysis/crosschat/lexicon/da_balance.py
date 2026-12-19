from lex import *
def dataset(ed):
    out=[]
    for r in read(ed):
        if r.kind not in ('P0','P1') or len(r.words)<5 or r.end:continue
        for i,w in enumerate(r.words[1:],1):
            if not w or any(x.startswith('<')for x in r.cuts[i-1:i+1]):continue
            t=re.search('i*.$',w)[0];root=w[:-len(t)]
            if not root.endswith('a'):continue
            out.append(dict(q=r.q,p=r.p,line=r.name,hand=r.hand,lang=r.lang,ill=r.ill,root=root,w=w,t=t,left=r.words[i-1],certain=int(',' not in r.cuts[i-1:i+1]),end=int(i==len(r.words)-1),M=int(t.endswith('m')),I=int(t=='iin')))
    return out
def test(data,mode):
    g=defaultdict(list)
    for r in data:
        if (mode=='other')==(r['root']=='da'):continue
        key=(r['hand'],r['lang'],r['ill'],r['root'])
        if mode!='base':
            if not r['left'] or mode=='clean' and not r['certain']:continue
            key+=r['left'],
        if mode=='page':key+=r['p'],
        g[key].append(r)
    mat=[];rng=np.random.default_rng(815);null=np.zeros(9999);out=[]
    for key,v in g.items():
        end=[r for r in v if r['end']];mid=[r for r in v if not r['end']]
        if not end or not mid:continue
        n=len(end);h=len(mid)
        m,i=[sum(r[k]for r in end) for k in ('M','I')]
        a,b=[sum(r[k]for r in mid) for k in ('M','I')]
        mat.append([n,m,n*a/h,i,n*b/h])
        z=rng.hypergeometric(m+i+a+b,n+h-m-i-a-b,n,len(null))
        null+=z-n*(m+i+a+b-z)/h
        for r in end:out.append({**r,'controls':h,'m0':a,'i0':b})
    A=np.array(mat);n,m,a,i,b=A.sum(0);diff=m+i-a-b
    boot=A[rng.integers(len(A),size=(9999,len(A)))].sum(1)
    ci=np.quantile((boot[:,1]-boot[:,2]+boot[:,3]-boot[:,4])/boot[:,0],[.025,.975])
    assert np.isclose((m+i)+0-a-b,diff)
    print(mode,len(A),np.round(A.sum(0),2),'diff',round(diff/n,4),'ci',np.round(ci,4),'perm',round((1+sum(abs(null)>=abs(diff)-1e-8))/10000,4))
    return out
if __name__=="__main__":
    for ed in ('ZL','IT'):
        data=dataset(ed);print(ed)
        for mode in ('base','previous','clean','page','other'):
            out=test(data,mode)
            if mode=='previous':write(D/(ed+'_da_balance.tsv'),out)
