from corpus import *
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import subprocess,os,sys,argparse
import numpy as np
def center(x):
    return x-x.mean(0,keepdims=True)-x.mean(1,keepdims=True)+x.mean()
def similarity(x):
    return np.corrcoef(center(x))
def gather(ed,mode,cache):
    a=np.stack([np.load(cache/f'{ed}_{mode}_{s}.npy') for s in SEEDS])
    scores=a[...,0]
    table=scores.mean((0,1))
    v=dict(words=np.array(inputs()[0]),sim=similarity(table),table=table,
           seeds=np.stack([similarity(q.mean(0)) for q in scores]),
           halves=np.stack([similarity(table[:,i::2]) for i in [0,1]]),
           ways=np.stack([similarity(q) for q in scores.mean(0)]),
           drop=similarity(table-a[...,1].mean((0,1))))
    name=ed if mode=='moe' else f'{ed}_{mode}'
    np.savez_compressed(D/f'out/{name}.npz',**v)
    print('ready',name,flush=True)
def main(jobs):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    words,slots=inputs()
    (D/'out').mkdir(exist_ok=True)
    write(D/'out/slots.tsv',slots)
    with TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=jobs) as pool:
        def execute(c):subprocess.run([sys.executable,'-B',str(D/'predict.py'),*map(str,c),tmp],env=env,check=True)
        for mode in ('moe','dense','init'):
            eds=EDS if mode!='init' else ['ZL']
            list(pool.map(execute,[(ed,s,mode) for ed in eds for s in SEEDS]))
            for ed in eds:gather(ed,mode,Path(tmp))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--jobs',type=int,default=5)
    main(ap.parse_args().jobs)
