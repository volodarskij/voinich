from pathlib import Path
import numpy as np,sys,re,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
fixed='--fixed' in sys.argv
if fixed:
    D=D/'fixed'
    D.mkdir(exist_ok=True)
rng=np.random.default_rng(470+int(fixed))
B=499
abc=' _oeaydiklrtnqshcpfmg'
bits=np.unpackbits(np.arange(32,dtype=np.uint8)[:,None],axis=1)[:,-5:]
def table(name,cols):
    t=csv.writer((D/name).open('w'),delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
stats=table('offsets.tsv','book sample metric offset N observed null delta z p_max')
freq=table('values.tsv','book sample offset byte count expected')
summary=table('tests.tsv','book sample metric observed null p')
for book in ['ZL','IT']:
    for sample in ['search','check']:
        rows=[r for r in read(book) if r.kind in ('P0','P1') and all(r.words) and len(r.words)>=3 and bool(int(re.search(r'\d+',r.p)[0])%3)==(sample=='search')]
        groups=[];x=[];starts=[];pos=[];moved=0
        for r in rows:
            starts.append(len(x)*5)
            d={}
            for wi,w in enumerate(r.words):
                if not fixed or 0<wi<len(r.words)-1:d.setdefault(len(w),[]).append(len(x))
                x.extend(map(abc.index,w+' '))
            x.pop()
            for l,g in d.items():
                if len(g)>1:groups.append((l,g))
            moved+=any(len({w for w in (r.words[1:-1] if fixed else r.words) if len(w)==l})>1 for l in d)
            pos.extend(starts[-1]+8*np.arange((len(' '.join(r.words))*5-7)//8))
        print(book,sample,len(rows),moved,len(pos))
        x=np.array(x,dtype=np.uint8)
        starts=np.array(starts)
        pos=np.array(pos)
        sizes=np.diff(np.r_[starts,len(x)*5])
        phases=np.exp(-2j*np.pi*np.arange(8)/8)
        phase_index=(np.arange(len(x)*5)-np.repeat(starts,sizes))%8
        phase=phases[phase_index]
        center=np.add.reduceat(phase,starts)*np.add.reduceat(bits[x].ravel(),starts)/sizes
        # Positions of all equal-length words, grouped by length and multiplicity.
        by={}
        for l,g in groups:by.setdefault((l,len(g)),[]).append(g)
        tasks=[]
        for (l,n),g in by.items():
            idx=np.array(g)[:,:,None]+np.arange(l)
            tasks.append((idx,np.arange(len(g))[:,None],x[idx]))
        hist=[];powers=[];repeat=[]
        edges=np.diff(pos)==8
        for trial in range(B+1):
            y=x.copy()
            if trial:
                for idx,i,values in tasks:
                    y[idx]=values[i,rng.random(idx.shape[:2]).argsort(1)]
            a=bits[y].ravel()
            powers.append(np.sum(abs(np.add.reduceat(phase*a,starts)-center)**2))
            v=np.zeros(len(a),dtype=np.uint8)
            v[:len(a)-7]=np.packbits(np.lib.stride_tricks.sliding_window_view(a,8),axis=1).ravel()
            z=v[pos[:,None]+np.arange(8)]
            if trial==0:
                for k in range(8):
                    assert np.array_equal(z[:,k],np.concatenate([np.packbits(a[t+k:t+k+8*((n-7)//8)]) for t,n in zip(starts,sizes)]))
            hist.append(np.bincount((z+np.arange(8)*256).ravel(),minlength=2048).reshape(8,256))
            repeat.append(np.sum((z[1:]==z[:-1])&edges[:,None],axis=0)/edges.sum())
        hist=np.array(hist)
        n=len(pos)
        assert np.all(hist.sum(2)==n)
        for k in range(8):
            for j in range(256):freq.writerow([book,sample,k,j,hist[0,k,j],hist[1:,k,j].mean()])
        p=hist/n
        def test(name,v):
            v=np.asarray(v)
            prob=(v>=v[0]).mean()
            summary.writerow([book,sample,name,v[0],v[1:].mean(),prob])
            print(name,round(v[0]/v[1:].mean(),5),prob)
        test('power8',powers)
        def entropy(a):return -(a*np.log2(np.maximum(a,1e-30))).sum(-1)
        H=entropy(p)
        test('JS',entropy(p.mean(1))-H.mean(1))
        for name,v in [('entropy',H),('collision',(hist*(hist-1)).sum(2)/(n*(n-1))),('adjacent',np.array(repeat))]:
            test(name+'_range',np.ptp(v,axis=1))
            diff=v-v.mean(1,keepdims=True)
            z=(diff-diff.mean(0))/np.maximum(diff.std(0),1e-14)
            peak=np.max(abs(z),axis=1)
            for k in range(8):
                stats.writerow([book,sample,name,k,edges.sum() if name=='adjacent' else n,v[0,k],v[1:,k].mean(),diff[0,k]-diff[1:,k].mean(),z[0,k],(peak>=abs(z[0,k])).mean()])
            print(name,v[0].argmin(),v[0].argmax(),np.round(z[0],2))
