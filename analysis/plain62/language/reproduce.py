from pathlib import Path
import tempfile,sys,subprocess,os

os.chdir(Path(__file__).resolve().parent)
def invoke(*args):
    subprocess.run(args,check=True)
invoke('sha256sum','-c','plan.sha256','index_plan.sha256','inputs.sha256')
with tempfile.TemporaryDirectory(dir='.') as folder:
    executable=Path(folder)/'anneal'
    invoke('g++','-std=c++17','-O3','anneal.cpp','-o',str(executable))
    os.environ['ANNEAL']=str(executable)
    for script in ('fit.py','test.py','index.py','edges.py','verify.py'):
        invoke(sys.executable,'-B',script)
invoke('sha256sum','-c','results.sha256')
