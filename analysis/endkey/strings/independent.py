from bank import *
from unbounded import dec,SIGNS
import subprocess,tempfile
def compile_solver(folder):
    exe=folder/'independent'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-o',exe,B/'independent.cpp'],check=True)
    return exe
def run(exe,c):
    small=exe.parent/'small';large=exe.parent/'large'
    r=subprocess.run([exe,small,large],input='\n'.join(sorted(c))+'\n',text=True,check=True)
    return [t.split() for t in small.read_text().splitlines()],[t.split() for t in large.read_text().splitlines()]
def main():
    c=banks()
    with tempfile.TemporaryDirectory() as name:
        exe=compile_solver(Path(name))
        a,b=run(exe,c)
        ref=list(csv.DictReader((B/'rare.tsv').open(),delimiter='\t'))
        assert {tuple(t) for t in b}=={tuple(row[s] for s in SIGNS[:8]) for row in ref}
        print('same complete list',len(b))
        write('single_start.tsv','q o k e ee d y',a)
        write('reversed_search.tsv',' '.join(SIGNS[:8]),b)
if __name__=='__main__':main()
