"""Replicate the experiments from local inputs, or verify saved tables with --fast."""
from pathlib import Path
import os,subprocess,sys,concurrent.futures,tempfile
D=Path(__file__).resolve().parent
os.environ['OPENBLAS_NUM_THREADS']='1'
def cmd(*args,folder='.',log=None):
    if args[0].endswith('.py'):args=(sys.executable,'-B',*args)
    print(folder,*args,flush=True)
    if log is None:subprocess.run(args,cwd=D/folder,check=True)
    else:
        with (D/log).open('w') as f:subprocess.run(args,cwd=D/folder,check=True,stdout=f)
def sums(*files,folder='.'):
    cmd('sha256sum','-c','--quiet',*files,folder=folder)
def western():
    cmd('run.py','verify')
    cmd('run.py','blind')
    sums('guesses.sha256')
    for s in ['ZL','IT','shuffle']:cmd('run.py',s)
def hidden():
    cmd('anyword.py','verify','trial','ZL','IT','shuffle',log='out/any.log')
    cmd('extend.py',log='out/extra.log')
def east():
    cmd('east.py',log='out/east.log')
def words():
    cmd('anagram.py')
    cmd('six.py',log='out/six.log')
def other():
    cmd('g++','-std=c++17','-O3','-march=native','scan.cpp','-o','scanner',folder='binary')
    for f,s in [('binary','test_scan.py'),('binary','search.py'),('calendar','test.py'),('margin','read.py'),('margin','interval.py'),('language','reproduce.py')]:
        cmd(s,folder=f)
def psalm():
    cmd('g++','-std=c++17','-O3','-fopenmp','null.cpp','-o','solver',folder='nulls')
    cmd('nulls.py',folder='nulls')
    cmd('g++','-std=c++17','-O3','check.cpp','-o','check',folder='psalm_check')
    cmd('run.py',folder='psalm_check')
    cmd('test.py',folder='psalm_check')
    cmd('validate.py',folder='nulls')
    cmd('transfer.py',folder='nulls')
    cmd('allkeys.py',folder='nulls',log='out/allkeys.log')
    cmd('read.py',folder='psalm_ink')
    cmd('check.py','--portable',folder='glance')
    cmd('display.py')
def main():
    sums('inputs.sha256','design.sha256','any_design.sha256','extra_design.sha256','anagram_design.sha256','east_design.sha256')
    sums('design.sha256',folder='nulls')
    sums('transfer_design.sha256','programs.sha256')
    if '--later' in sys.argv:
        psalm()
    elif '--fast' not in sys.argv:
        cmd('make.py',folder='trial')
        sums('design.sha256')
        for src,exe in [('match','matcher'),('any','anyword')]:cmd('g++','-std=c++17','-O3','-march=native',src+'.cpp','-o',exe)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1 if '--serial' in sys.argv else 5) as executor:
            jobs=[executor.submit(f) for f in (east,hidden,western,words,other)]
            for j in jobs:j.result()
        psalm()
    sums('guesses.sha256','results.sha256')
    sums('inputs.sha256','results.sha256',folder='language')
    sums('measurements.sha256',folder='glance')
    for sub in ['margin','calendar','psalm_ink']:sums('manifest.sha256',folder=sub)
    print('OK')
if __name__=='__main__':main()
