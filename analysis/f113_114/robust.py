from pair import *
tab=[];sub=[]
for book in ('ZL','IT'):
    rng=np.random.default_rng(82)
    rows=[r for r in read('modifiers/'+book) if r['quire']=='T' and r['kind']=='D']
    lines=read('grid16/'+book)
    mx=np.zeros(5000);results=[]
    for page in dict.fromkeys(r['page'] for r in rows):
        s=[r for r in rows if r['page']==page]
        g=[r for r in lines if r['page']==page]
        if len(s)<16:continue
        v=np.array([[sum(int(r['bit']) for r in s if r['line']==l['line']),sum(r['line']==l['line'] for r in s)] for l in g])
        labels=np.cumsum([l['linked']=='0' for l in g])
        perm=rng.random((4999,labels[-1]+1))[:,labels].argsort(1,kind='stable')
        a,c=v[np.vstack((np.arange(len(g)),perm))].cumsum(1).transpose(2,0,1)
        n=len(s);m=a[0,-1];ok=(c>=8)&(c<=n-8);c=np.clip(c,1,n-1)
        t=(ll(a,c)+ll(m-a,n-c)-ll(m,n))/np.log(2)
        t[~ok]=-np.inf
        val=t.max(1);mx=np.maximum(mx,val)
        results.append((book,page,val[0],np.mean(val>=val[0]-1e-8)))
    for r in results:tab.append([*r,np.mean(mx>=r[2]-1e-8)])
    for name,pred in [('all',lambda r:True),('without_aiin',lambda r:r['base']!='aiin'),('without_y',lambda r:r['left'][-1]!='y'),('no_second',lambda r:r['word']!='2'),('bothCuts',lambda r:r['base']!='aiin' and r['left'][-1]!='y')]:
        for page in [A,B,'f114v']:
            v=[r for r in rows if r['page']==page and pred(r)]
            sub.append([book,page,name,*[t for side in [True,False] for w in [[int(r['bit']) for r in v if (int(r['line'])<=22)==side]] for t in (sum(w),len(w))]])
save('allblocks','book page gainBits pPage pQuire',tab)
save('sensitivity','book page condition onesUpper nUpper onesLower nLower',sub)
