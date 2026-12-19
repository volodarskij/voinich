from run import *
import os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor

def repeats(jobs):
    summary=[]
    raw=[]
    with tempfile.TemporaryDirectory() as folder:
        def job(args):
            partition,f=args
            env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
            subprocess.run([sys.executable,'-B',str(HERE/'repeat.py'),'fold',str(f),str(partition),folder],env=env,check=True)
        with ThreadPoolExecutor(jobs) as pool:list(pool.map(job,[(p,f) for p in range(69104,69108) for f in range(5)]))
        for p in range(69103,69108):
            a=read(HERE/'scores.tsv') if p==69103 else [r for f in range(5) for r in read(Path(folder)/f'scores{p}_{f}.tsv')]
            raw.extend(dict(partition=p,**r) for r in a)
            for mode in ['common',*MODES]:
                vals=np.array([[float(r[c]) for c in ['ap','top20','topK']] for r in a if r['method']==mode])
                assert vals.shape==(5,3)
                summary.append(dict(partition=p,method=mode,ap=vals.mean(0)[0],top100=vals.sum(0)[1],top213=vals.sum(0)[2]))
        write(HERE/'repeated_folds.tsv',raw)
        write(HERE/'repeated.tsv',summary)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='fold':run(int(sys.argv[2]),int(sys.argv[3]),Path(sys.argv[4]))
    else:repeats(int(sys.argv[1]) if len(sys.argv)>1 else 3)
