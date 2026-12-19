"""Make compact inputs for fit.cpp. All versions have the same 199 shuffles."""
from names import *
import subprocess,tempfile,os
def input_data(n):
    rng=random.Random(8733)
    orders=[list(range(10))]+[rng.sample(range(10),10) for _ in range(n)]
    rows=[str(len(orders))]+[''.join(map(str,p)) for p in orders]
    for ed,g,b in product(['IT','ZL'],[True,False],[False,True]):
        seq=sequences(data(ed),g,b)
        for group in ['notes','signs','months']:
            rows.append(' '.join((ed,'joined' if g else 'simple','back' if b else 'forward',group)))
            rows.append(' '.join(targets(group)))
            for col in seq:rows.append('?'.join(s for a,p,s in col))
    return '\n'.join(rows)+'\n'
def run(n=199,jobs=2):
    with tempfile.TemporaryDirectory() as t:
        exe=t+'/fit'
        subprocess.run(['g++','-O3','-std=c++17','-march=native','-fopenmp',str(B/'fit.cpp'),'-o',exe],check=True)
        file=B/'double_shuffles.tsv' if n==199 else Path(t)/'tmp.tsv'
        with file.open('w') as fp:
            subprocess.run([exe],input=input_data(n),text=True,check=True,stdout=fp,env={**os.environ,'OMP_NUM_THREADS':str(jobs)})
        if n!=199:print(file.read_text()[:1200])
    if n==199:summary()
def summary():
    rows=read('double_shuffles.tsv');bins=defaultdict(list)
    pos=Counter()
    for r in rows:
        ctx=tuple(r[k] for k in ('ed','units','direction','list'))
        j=int(r['trial']);v=int(r['tuples'])
        bins[ctx].append((j,v))
        pos[j]+=int(v>0)
    totals=[]
    for ctx,items in bins.items():
        v=[x for j,x in sorted(items)]
        totals.append((*ctx,v[0],sum(bool(i) for i in v[1:]),sum(i>=v[0] for i in v[1:]),max(v[1:]),sum(v[1:])/199))
    assert len(pos)==200
    totals.append(('any','any','any','any',pos[0],sum(pos[j]>0 for j in range(1,200)),sum(pos[j]>=pos[0] for j in range(1,200)),max(pos[j] for j in range(1,200)),sum(pos[j] for j in range(1,200))/199))
    write('double_summary.tsv','ed units direction list original positive at_least maximum mean',totals)
    joint=[]
    for j in range(200):
        sel=[r for r in rows if int(r['trial'])==j]
        assert len(sel)==24 and len({r['order'] for r in sel})==1
        ns=[int(r['tuples']) for r in sel]
        joint.append((j,sel[0]['order'],sum(n>0 for n in ns),max(ns),sum(ns)))
    write('shuffle_joint.tsv','trial order positive maximum sum',joint)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))
