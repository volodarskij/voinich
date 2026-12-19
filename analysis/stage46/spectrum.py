from pathlib import Path
import numpy as np,sys,csv,re
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rng=np.random.default_rng(46)
abc=' _oeaydiklrtnqshcpfmg'
bits=np.array([[int(b) for b in f'{i:05b}'] for i in range(len(abc))])
B=499
out=csv.writer((D/'results.tsv').open('w'),delimiter='\t',lineterminator='\n')
out.writerow('book axis metric period pairs_or_groups observed null z p p_max'.split())
def report(axis,metric,periods,values,n):
    sd=values.std(0)
    z=(values-values.mean(0))/np.where(sd<1e-10,1,sd)
    peak=np.max(np.abs(z),axis=1)
    p=(np.abs(z)>=np.abs(z[0])).mean(0)
    adj=(peak[:,None]>=np.abs(z[0])).mean(0)
    for i,k in enumerate(periods):
        out.writerow([book,axis,metric,k,n[i],values[0,i],values[1:,i].mean(),z[0,i],p[i],adj[i]])
    print(axis,metric,'best',[(int(periods[i]),round(float(z[0,i]),2),float(adj[i])) for i in np.argsort(-abs(z[0]))[:4]])
def horizontal(rows):
    # Stable sort word chunks with a trailing separator, then remove final space.
    size=max(len(r.s) for r in rows)*5
    L=1<<(2*size-1).bit_length()
    power=np.zeros((B+1,L//2+1))
    lens=[]
    for r in rows:
        words=r.words
        x=np.array([abc.index(c) for c in r.s+' '])
        group=np.repeat(np.arange(len(words)),[len(w)+1 for w in words])
        keys=rng.random((B+1,len(words)))
        keys[0]=np.arange(len(words))
        perm=keys[:,group].argsort(axis=1,kind='stable')[:,:-1]
        a=bits[x[perm]].reshape(B+1,-1).astype(float)
        lens.append(a.shape[1])
        a-=a.mean(1,keepdims=True)
        power+=abs(np.fft.rfft(a,n=L))**2
    ac=np.fft.irfft(power,n=L)[:,:size]
    k=np.arange(1,101)
    pairs=np.maximum(0,np.array(lens)[:,None]-k).sum(0)
    report('bits','acf',k,ac[:,k]/ac[:,[0]],pairs)
    k=np.arange(2,101)
    cos=np.cos(2*np.pi*np.arange(1,size)[:,None]/k)
    report('bits','power',k,1+2*(ac[:,1:]@cos)/ac[:,[0]],np.full(len(k),len(rows)))
def vertical(groups,page=False):
    K=max(map(len,groups))
    print('groups',len(groups),'max',K)
    lag=np.arange(1,min(13,K))
    periods=np.arange(2,13)
    for axis in ['line_bits','composition','initial']:
        ac=np.zeros((B+1,K))
        counts=np.zeros(K,int)
        spec=np.zeros((B+1,len(periods)))
        used=np.zeros(len(periods),int)
        for g in groups:
            n=len(g)
            x=np.array([np.bincount([abc.index(c) for c in r.s],minlength=len(abc))/len(r.s) for r in g])
            if axis=='line_bits':x=x@bits
            if axis=='initial':x=np.eye(len(abc))[[abc.index(r.s[0]) for r in g]]
            x-=x.mean(0)
            gram=x@x.T
            order=(rng.random((B+1,n))+np.array([r.block if page else 0 for r in g])).argsort(1)
            order[0]=np.arange(n)
            cov=np.array([gram[order[:,:n-j],order[:,j:]].sum(1) for j in range(n)]).T
            ac[:,:n]+=cov
            counts[:n]+=np.arange(n,0,-1)
            keep=periods*2<=n
            if keep.any():
                spec[:,keep]+=cov[:,[0]]+2*cov[:,1:]@np.cos(2*np.pi*np.arange(1,n)[:,None]/periods[keep])
                used[keep]+=1
        report(('page_' if page else '')+axis,'acf',lag,ac[:,lag]/ac[:,[0]],counts[lag])
        report(('page_' if page else '')+axis,'power',periods[used>0],spec[:,used>0]/used[used>0],used[used>0])
for book in ['ZL','IT']:
    groups=[];prev=None;rows=[]
    for r in read(book):
        r.s=' '.join(r.words)
        if r.kind not in ('P0','P1') or not all(r.words) or len(r.s)<4 or int(re.search(r'\d+',r.p)[0])%3==0:
            prev=None
            continue
        if prev!=r.p or r.start:groups.append([])
        groups[-1].append(r)
        prev=None if r.end else r.p
        if len(r.words)>=3:rows.append(r)
    print(book,len(rows))
    vertical([g for g in groups if len(g)>=4])
    horizontal(rows)

rng=np.random.default_rng(460)
for book in ['ZL','IT']:
    pages=[];prev=None;block=0
    for r in read(book):
        r.s=' '.join(r.words)
        if r.kind not in ('P0','P1') or not all(r.words) or len(r.s)<4 or int(re.search(r'\d+',r.p)[0])%3==0:
            prev=None
            continue
        if prev!=r.p:pages.append([])
        if r.start:block+=1
        r.block=block
        pages[-1].append(r)
        if r.end:block+=1
        prev=r.p
    print('page',book)
    vertical([g for g in pages if len(g)>=4],True)
