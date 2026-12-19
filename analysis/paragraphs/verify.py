"""Run in a temporary copy. Use --full for inference or --retrain to include upper-level training."""
from package import HERE,BASE,TITLE,files
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,subprocess,csv,shutil,sys,os
from collections import Counter
import argparse

def verify_files():
    for folder in (HERE,HERE/'alignment',HERE/'controls',HERE/'sim'):
        for f in folder.iterdir():
            if f.suffix!='.sha256' and f.name!='SHA256SUMS':continue
            base=BASE if folder.name=='alignment' and f.name=='SHA256SUMS' else folder
            for line in f.read_text().splitlines():
                signature,name=line.split('  ',1)
                assert hashlib.sha256((base/name).read_bytes()).hexdigest()==signature,name
    def rows(name):
        with (HERE/'results'/(name+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
    saved=rows('states')
    by={(r['ed'],r['page'],r['para']):r for r in saved}
    assert len(by)==len(saved)==2311
    assert Counter(r['ed'] for r in saved)=={'ZL':701,'IT':710,'chain':300,'iid':300,'plain':300}
    for r in saved:
        for kind in ('prior','post'):
            a=[float(r[kind+str(j)]) for j in range(1,5)]
            assert min(a)>=0 and abs(sum(a)-1)<1e-9
        assert int(r['label'])==1+a.index(max(a))
    seq=rows('sequences')
    assert len(seq)==203 and sum(int(r['paired']) for r in seq)==660
    assert sum(int(r['matches']) for r in seq)==364
    for r in seq:
        for j,z in enumerate(r['ZL'].split(),1):
            assert by['ZL',r['page'],str(j)]['label']==z
    print('Verified hashes, state probabilities and coverage',flush=True)

def replay(dest,retrain):
    for p in files():
        copy=dest/p.relative_to(BASE)
        copy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,copy)
    root=dest/'analysis/paragraphs'
    env=dict(os.environ,PY=sys.executable,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    def task(cmd):
        args=cmd.split()
        if args[0]!='bash':args.insert(0,sys.executable)
        print(cmd,flush=True)
        subprocess.run(args,cwd=root,check=True,env=env)
    shutil.rmtree(root/'results')
    (root/'results').mkdir()
    (dest/(TITLE+'.html')).unlink()
    if retrain:
        shutil.rmtree(root/'net')
        task('bash train.sh')
    task('test_model.py')
    for cmd in ('alignment/match.py','sim/check.py','controls/adjacency.py','controls/verify.py','infer.py','assess.py',
                'bash combine.sh' if retrain else 'stacked.py','viewer.py'):
        task(cmd)
    for name in ('results','alignment','controls','net'):
        for p in (HERE/name).glob('*'):
            if p.is_file():assert p.read_bytes()==(root/p.relative_to(HERE)).read_bytes(),p.name
    assert (dest/(TITLE+'.html')).read_bytes()==(BASE/(TITLE+'.html')).read_bytes()
    print('All inference tables, control results, weights and viewer match')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--retrain',action='store_true')
    args=ap.parse_args()
    verify_files()
    if args.full or args.retrain:
        with TemporaryDirectory() as d:replay(Path(d),args.retrain)
