from shared import *
import subprocess,tempfile,os
def compile_solver(folder):
    exe=folder/'bound'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-o',exe,B/'bound.cpp'],check=True)
    return exe

def solve(exe,c,k,rev=None,cols=None):
    if cols is None:
        if rev is None:rev=index(c,True,5)[1]
        cols=[col for col,m in grids(rev,36-k)]
    assert all('#' not in w and w.isascii() for w in c)
    raw=[str(k),str(len(c)),*sorted(c),str(len(cols))]
    raw.extend(' '.join(t or '#' for t in s) for s in cols)
    r=subprocess.run([exe],input='\n'.join(raw)+'\n',text=True,capture_output=True)
    if r.returncode:raise RuntimeError(r.stderr)
    stats=dict((k,int(v)) for k,v in (bit.split('=') for bit in r.stderr.split()))
    samples=[r.split() for r in r.stdout.splitlines()]
    return stats,samples

if __name__=='__main__':
    c=next(c for name,c in bank() if name=='LatinAll')
    with tempfile.TemporaryDirectory() as name:
        exe=compile_solver(Path(name))
        rev=index(c,True,5)[1]
        for k in (3,5,7,9):
            counts,samples=solve(exe,c,k,rev)
            print(k,counts,samples[:1],flush=True)
