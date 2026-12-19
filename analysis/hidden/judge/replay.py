"""Reproduce the discovery diagnostics in this directory, independent of scorer or answers."""
import csv, subprocess, sys
from pathlib import Path
import zlib
import numpy as np

def run(name,*options):
    print('>>>',name,*options,flush=True)
    subprocess.run([sys.executable,'-B',name,*options],check=True)

def main():
    run('modelprobe.py')
    run('features.py')
    run('compare.py')
    run('features.py','public')
    run('compare.py','public')
    run('detect2.py')
    run('arith.py')
    run('qsearch.py')
    from precision import clear,redo,readall,p,y,encode,phrase
    ids=np.flatnonzero(clear)
    print('Float32, lengths',[(width,sum(bool(phrase(encode(pr,yy,width))) for pr,yy in zip(p[clear],y[clear]))) for width in [32,48,64,96,128,192,256,512]])
    for b in [1,2,64]:
        print('Float32 sequential, batch',b,sum(map(bool,readall(redo(ids,b,seq=False,pad=1),ids))))
    from reader import checked_phrase
    Path('resids.npz').unlink(missing_ok=True)
    run('residual.py')
    from residual import bits,code,L
    from residual import d1,d2,sus,blank,test,m1,m2
    from detect2 import resid
    print('Float64')
    print('Shared phrases',len((set(m1)&set(m2))-{''}))
    for vals,k in [(bits,d1),(code,d2)]:
        print('Readable and CRC32',sum(bool(checked_phrase(bytes(i))) for i in vals),sum(k))
    for k in [d1,d2,sus,blank,~test]:
        ll=np.array(L)[k,:280].sum(1)
        print('n and parity llr',len(ll),ll.min(),np.median(ll),ll.max())
    resid(blank)
    run('quant.py')
if __name__=='__main__':main()
