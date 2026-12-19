"""Enumerate every key on the pair alone. Find all smallest contradictory additions."""
from unbounded import *
from pathlib import Path
import subprocess,tempfile
from itertools import combinations
ANCHOR=['qokeeody','qokeody']
F66=['qokeey','qokey','qokeedy','qokedy','qoky','oky','okedy','okeody','kedy','keody','kody','ykeeody','dyky','dy']
FREQ=['keedy','keey','okeeo','qoeedy','ykeey','qo','qokeeo','qoeey','qokeed','okeeody','ykeedy','qok','keeody','qody','ky','keeo','oeedy','oy','ody','qokeo']
CHART=sorted(set(F66+FREQ+['okey','okeey','okeedy','ok','o','y','qoked','key','qokeod','oeey','qoedy','qoeeody']))
assert len(CHART)==len(set(CHART))<=64
SIG='q o k e ee d y'.split()
def compile_solver(folder):
    exe=folder/'pair'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-o',exe,B/'pair.cpp'],check=True)
    return exe
def run(exe,c,req):
    inp=exe.parent/'words';out=exe.parent/'masks'
    inp.write_text(' '.join(req))
    subprocess.run([exe,inp,out],input='\n'.join(sorted(c))+'\n',text=True,check=True)
    tables=[{},{}]
    for line in out.read_text().splitlines():
        m,b,n,*v=line.split();m,b,n=map(int,(m,b,n))
        key=dict(zip(SIG,v))
        assert ('e' in key) and (key['e']==key['ee'])==m
        assert all(dec(w,key) in c for w in ANCHOR)
        if len(tables[m])%103==0 or len(req)<10:
            assert b==sum(1<<j for j,w in enumerate(req) if dec(w,key) in c)
        tables[m][b]=(n,v)
    return tables
def flag(words):return sum(1<<CHART.index(w) for w in words)

def main():
    from simplify import summarize
    c=banks()
    with tempfile.TemporaryDirectory() as name:tables=run(compile_solver(Path(name)),c,CHART)
    from drop_one import mask_checks
    mask_checks(tables)
    write('pair_order.tsv','bit word',enumerate(CHART))
    data=[(b,n,m) for m,t in enumerate(tables) for b,(n,v) in t.items()]
    summarize(data)
if __name__=='__main__':main()
