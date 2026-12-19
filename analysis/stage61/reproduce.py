"""Re-run the published searches locally. Use --fast to audit stored tables."""
import os,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
def run(*a,folder=here,log=None):
    cmd=list(a)
    if cmd[0].endswith('.py'): cmd=[sys.executable,'-B']+cmd
    print(folder.name,' '.join(cmd),flush=True)
    if log is None:subprocess.run(cmd,cwd=folder,check=True)
    else:
        with (folder/log).open('w') as f:subprocess.run(cmd,cwd=folder,stdout=f,check=True)
os.environ['OPENBLAS_NUM_THREADS']='1'
run('sha256sum','-c','--quiet','inputs.sha256','design.sha256','stream_design.sha256')
run('test_search.py')
run('reader.py')
if '--fast' not in sys.argv:
    run('identify.py','blind')
    run('sha256sum','-c','predictions.sha256')
    run('identify.py','scan',log='out/scan.log')
    run('exact.py',log='out/strict.log')
    run('follow.py')
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'stream'
        run('g++','-std=c++17','-O3','stream.cpp','-o',str(exe))
        os.environ['STREAM_EXE']=str(exe)
        run('stream.py','verify')
        run('stream.py',log='out/stream.log')
    run('reproduce.py',folder=here/'inverse')
    run('run.py',folder=here/'anchor')
    run('certify.py',folder=here/'lexicon',log='report.txt')
    run('count.py',folder=here/'lexicon',log='count.txt')
run('sha256sum','-c','--quiet','manifest.sha256',folder=here/'anchor')
run('sha256sum','-c','--quiet','results.sha256',folder=here/'inverse')
run('sha256sum','-c','--quiet','results.sha256','predictions.sha256')
print('OK')
