from experiment import *
from collections import Counter
def gram(x):
    v=np.sqrt(x/np.maximum(x.sum(1,keepdims=True),1))
    return v@v.T
def text(book):
    words={};lines=read('grid16/'+book+'.tsv')
    for r in lines:
        for w in r['words'].split():
            if w!='?':words.setdefault(w,len(words))
    x=np.zeros((P,len(words)));h=np.zeros((P,16));a=np.zeros((P,19));layout=np.zeros((P,4))
    for r in lines:
        i=idx[r['page']]
        layout[i]+=[1,int(r['length']),len(r['words'].replace(' ','')),r['hex'].count('?')]
        for c in r['hex']:
            if c!='?':h[i,int(c,16)]+=1
        for w in r['words'].split():
            if w=='?':continue
            x[i,words[w]]+=1
            for c in w:a[i,'oeaydiklrtnqshcpfmg'.index(c)]+=1
    counts=np.zeros((P,2,6,2))
    for r in read('modifiers/'+book+'.tsv'):
        counts[idx[r['page']],int(r['kind']=='D'),'ynrls'.find(r['left'][-1]),int(r['bit'])]+=1
    pr=(counts[:,:,:,1].sum(0)+.5)/(counts.sum((0,3))+1)
    ctx=(counts[:,:,:,1]+4*pr)/(counts.sum(3)+4)
    t=ctx.reshape(P,-1);layout=np.log1p(layout)
    return dict(words=gram(x),grid16=gram(h),signs=gram(a),QD=t@t.T,layout=layout@layout.T)
def distance(k):
    return np.maximum(0,k.diagonal()[:,None]+k.diagonal()[None,:]-2*k)
out=[]
Y={k:distance(v) for k,v in kernels(np.ones(P,bool)).items() if k in ('color','counts','objects','grid','all')}
for book in ('ZL','IT'):
    X={k:distance(v) for k,v in text(book).items()}
    for control in ('quire','matched'):
        rng=np.random.default_rng(77);g=defaultdict(list)
        for i,r in enumerate(meta):
            if r['samples']=='0' or sum(a['sha256']==r['sha256'] for a in meta)>1:continue
            key=(r['quire'],) if control=='quire' else (r['quire'],r['hand'],r['section'])
            g[key].append(i)
        groups=[v for v in g.values() if len(v)>2]
        order=np.tile(np.arange(P),(2000,1))
        left=[];right=[];blocks=[]
        for v in groups:
            order[1:,v]=rng.permuted(order[1:,v],axis=1)
            i,j=np.triu_indices(len(v),1);start=len(left)
            left.extend(np.array(v)[i]);right.extend(np.array(v)[j]);blocks.append(slice(start,len(left)))
        def center(x):
            for block in blocks:x[:,block]-=x[:,block].mean(1,keepdims=True)
            return x/np.linalg.norm(x,axis=1,keepdims=True)
        tx=center(np.array([v[left,right] for v in X.values()]))
        scores=[]
        for v in Y.values():
            ty=center(v[order[:,left],order[:,right]])
            scores.append(ty@tx.T)
        z=np.stack(scores,axis=1)
        zn=(z-z.mean(0))/np.maximum(z.std(0),1e-10)
        peak=abs(zn).max((1,2))
        for i,vis in enumerate(Y):
            for j,txt in enumerate(X):
                c=abs(zn[0,i,j])
                out.append([book,control,vis,txt,sum(map(len,groups)),len(left),round(z[0,i,j],5),np.mean(abs(zn[:,i,j])>=c-1e-10),np.mean(peak>=c-1e-10)])
save('similarity','book control image text pages pairs correlation p pMax25',out)
