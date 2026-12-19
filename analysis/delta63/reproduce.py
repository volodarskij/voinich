"""Reproduce the experiments on local inputs. Intended to run from an extracted copy."""
from pathlib import Path
import sys,subprocess,hashlib,os,argparse,re
B=Path(__file__).resolve().parent
os.environ['OPENBLAS_NUM_THREADS']='1'
versions=['ZL','IT','mix1','mix2','mix3','ZL+']
def run(folder,*args):
    print(folder,*args,flush=True)
    if args[0].endswith('.py'):args=(sys.executable,'-B',*args)
    subprocess.run(args,cwd=B/folder,check=True)
def compile_native(folder,name,parallel=False):
    run(folder,'g++','-std=c++17','-Wall','-O3','-march=native',*(['-fopenmp'] if parallel else []),name+'.cpp','-o',name)
def check():
    run('.','sha256sum','-c','--quiet','inputs.sha256','outputs.sha256')
def pages():
    run('.','view.py');run('chant','build.py')
    for fname in ('read.html','f108r.html','materials/inspect.html'):
        src=(B/fname).read_text()
        for href in re.findall(r'href="([^"]+)"',src.split('<script>')[0]):
            if href.startswith('http'):continue
            assert ((B/fname).parent/href.split('#')[0]).is_file(),href
        for js in re.findall(r'<script>(.*?)</script>',src,flags=re.S):
            subprocess.run(['node','--check'],text=True,input=js,check=True)
    for p in ('f77r','f80r','f106r','f108r','f114v','f115r'):
        assert (B.parent/'stage38/cache'/f'{p}.jpg').is_file()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--fast',action='store_true')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--supplement',action='store_true')
    opt=parser.parse_args()
    check()
    run('.','core.py')
    for d,tag,par in [('projection','project',True),('edit','stream',False),('chant','fixed',False),('tolerant','errors',False)]:
        compile_native(d,tag,par)
    run('projection','check.py')
    if opt.full:
        run('projection','resume.py',*versions)
        run('projection','direct.py',*versions)
    run('projection','inspect_hits.py',*versions)
    run('projection','shared.py',*versions)
    run('projection','anchored.py')
    run('edit','extract.py','test')
    if opt.full:
        run('edit','triples.py')
        run('edit','extract.py','check','ZL','IT','mix')
        run('edit','sanctus.py')
    run('edit','examine.py')
    run('chant','search.py','check',*(['read'] if opt.full else []))
    run('chant','local.py')
    run('chant','reflection.py')
    if opt.full:
        run('chant','cross.py')
        run('chant','latin.py')
    run('tolerant','query.py')
    run('tolerant','verify.py')
    if opt.full:
        for stem,src in (('plain','plain'),('shuffled','shuffled'),('loose','plain'),('sloose','shuffled')):
            with (B/'tolerant'/(stem+'.raw')).open('wb') as f,(B/'tolerant'/(stem+'.stats')).open('wb') as info:
                k=29 if 'loose' in stem else 35
                args=['./errors',src+'.txt','references.txt','14',str(k),str(k),'44' if k==29 else '59','59']
                subprocess.run(args,cwd=B/'tolerant',stdout=f,stderr=info,check=True)
    if opt.supplement:run('tolerant','batch.py','plain','shuffled')
    run('tolerant','report.py')
    pages()
    check()
    print('All checks passed',flush=True)
if __name__=='__main__':main()
