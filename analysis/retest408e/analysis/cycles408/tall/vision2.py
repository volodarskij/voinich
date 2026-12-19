"""Replay all 5 seeds; check for any difference at the first 12,300 input windows."""
from vision import *
def repeat():
    torch.set_num_threads(3);torch.use_deterministic_algorithms(True)
    rows=read('strokes.tsv')
    sel=np.array([r['used']=='1' and r['hand']!='4' for r in rows])
    y=torch.tensor([1. if r['label']=='a' else -1. for r in rows if r['used']=='1' and r['hand']!='4'])
    x=normalize(np.load(B/'strokes.npz')['x'][sel])
    pairs=np.load(T/'private.npz')
    orig=normalize(pairs['samples']);extra=normalize(pairs['repeat'])
    # Score the original and additional series in a single pass
    # (no training on any target).
    check=torch.cat([orig,extra])
    allscores=[]
    for seed in seeds:
        start=time.time()
        allscores.append(learn(x,y,check,seed))
        print(seed,len(x),round(time.time()-start,1),flush=True)
    label=' '.join('run'+str(i) for i in range(1,6))
    tbl('repeat_network',label,np.stack(allscores,axis=1)[len(orig):])
    old=np.array([list(map(float,r.values())) for r in get('oval_network')])
    err=np.abs(old-np.stack(allscores,axis=1)[:len(orig)])
    tbl('repeat_error','seed largest same_sign n',[[seed,er.max(),int(np.sum((a[:len(orig)]>0)==(old[:,j]>0))),len(orig)] for j,(seed,a,er) in enumerate(zip(seeds,allscores,err.T))])
    print(err.max())
if __name__=='__main__':repeat()
