from pathlib import Path
import numpy as np,sys,re
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rng=np.random.default_rng(461)
abc=' _oeaydiklrtnqshcpfmg'
bits=np.array([[int(b) for b in f'{i:05b}'] for i in range(32)])
codes=bits[np.array([np.arange(21)]+[np.r_[0,1,rng.permutation(np.arange(2,32))[:19]] for _ in range(500)])]
B=99
for book in ['ZL','IT']:
    rows=[r for r in read(book) if r.kind in ('P0','P1') and all(r.words) and len(r.words)>=3 and int(re.search(r'\d+',r.p)[0])%3]
    for fixed in [False,True]:
        g=np.zeros((B+1,21,21),complex)
        for r in rows:
            s=' '.join(r.words)
            x=np.array([abc.index(c) for c in s+' '])
            group=np.repeat(np.arange(len(r.words)),[len(w)+1 for w in r.words])
            keys=rng.random((B+1,len(r.words)))
            if fixed:keys[:,0],keys[:,-1]=-1,2
            keys[0]=np.arange(len(r.words))
            perm=keys[:,group].argsort(axis=1,kind='stable')[:,:-1]
            z=np.exp(-2j*np.pi*np.arange(len(s))*5/8)
            a=np.zeros((B+1,21),complex)
            np.add.at(a,(np.arange(B+1)[:,None],x[perm]),z)
            a-=z.sum()*np.bincount(x[:-1],minlength=21)/len(s)
            g+=a[:,:,None]*a[:,None,:].conj()
        v=codes@np.exp(-2j*np.pi*np.arange(5)/8)
        p=(g.reshape(B+1,-1)@(v[:,:,None]*v[:,None,:].conj()).reshape(len(v),-1).T).real
        ratio=p[0]/p[1:].mean(0)
        print(book,fixed,ratio[0],np.mean(p[:,0]>=p[0,0]),sum(ratio[1:]>1),np.percentile(ratio[1:],[5,50,95]))
