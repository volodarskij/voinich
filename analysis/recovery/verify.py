"""Run verification in an isolated copy. No writes to the original archived results."""
from package import HERE,BASE,TITLE,files
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,subprocess,csv,shutil,sys,os
from collections import Counter
import argparse

def verify_files():
    for folder in (HERE,HERE/'blind',HERE/'private',HERE/'structure'):
        for f in folder.iterdir():
            if f.suffix!='.sha256' and f.name!='SHA256SUMS':continue
            for line in f.read_text().splitlines():
                signature,name=line.split('  ',1)
                assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==signature,name
    def rows(name):
        with (HERE/name).open() as f:return list(csv.DictReader(f,delimiter='\t'))
    def by(name):
        rr=rows(name)
        d={r['id']:r for r in rr}
        assert len(d)==len(rr)
        return d
    all_ids=set()
    for name,n in [('train',96),('dev',320),('test',200)]:
        docs=[json.loads(line) for line in (HERE/f'public/{name}.jsonl').read_text().splitlines()]
        ids={r['id'] for r in docs}
        assert len(docs)==len(ids)==n and not all_ids&ids
        all_ids.update(ids)
        assert all(len(r['lines'])==30 and all(len(line)==10 and all(line) for line in r['lines']) for r in docs)
    ref=by('private/truth.tsv')
    blind=by('out/blind.tsv')
    known=by('out/unlocked.tsv')
    assert set(ref)==set(blind)==set(known)==ids
    assert {r['message'] for r in ref.values() if r['message']}==set((HERE/'private/phrases.txt').read_text().splitlines())
    assert len({r['message'] for r in ref.values()})==161
    assert Counter((r['lang'],r['method']) for r in ref.values())=={(l,m):20 for l in 'AB' for m in ['none','interval','interval_pad','parity','parity_pad']}
    for k,t in ref.items():
        assert blind[k]['message']==(t['message'] if t['method']=='parity' else '')
        assert known[k]['message']==t['message']
    counts=Counter(ref[k]['method'] for k,v in blind.items() if float(v['score'])>=.5)
    assert counts=={'none':2,'parity':40,'interval':27,'parity_pad':40}
    neutral={json.loads(s)['id'] for s in (HERE/'out/empty.jsonl').read_text().splitlines()}
    assert neutral=={k for k,t in ref.items() if t['method']=='none'}==set(by('out/structure/pages.tsv'))
    print('Prior hashes, 616 independent IDs, labels, blind and full answers checked',flush=True)

def replay(dest,full):
    for p in files():
        copy=dest/p.relative_to(BASE)
        copy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,copy)
    root=dest/'analysis/recovery'
    env=dict(os.environ,PY=sys.executable,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    def task(cmd,cwd=root):
        args=cmd.split()
        if args[0]!='bash':args.insert(0,sys.executable)
        print(cmd,flush=True)
        subprocess.run(args,cwd=cwd,check=True,env=env)
    task('blind/verify.py')
    task('blind/reader.py public/test.jsonl replay.tsv')
    assert (root/'replay.tsv').read_bytes()==(root/'out/blind.tsv').read_bytes()
    if not full:return
    shutil.rmtree(root/'out')
    (root/'out').mkdir()
    (dest/(TITLE+'.html')).unlink()
    task('sanity.py')
    task('checks.py',root/'structure')
    task('trial.py')
    task('predict.py calibrate')
    task('bash run_test.sh')
    task('memory.py ../out/empty.jsonl ../out/structure',root/'structure')
    for cmd in ('contexts.py','distance.py','grade.py','grid.py','viewer.py'):task(cmd)
    for p in (HERE/'out').rglob('*'):
        if p.is_file():assert p.read_bytes()==(root/p.relative_to(HERE)).read_bytes(),p.name
    assert (dest/(TITLE+'.html')).read_bytes()==(BASE/(TITLE+'.html')).read_bytes()
    print('All inference tables, controls and viewer reproduced byte for byte')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true')
    args=ap.parse_args()
    verify_files()
    with TemporaryDirectory() as d:replay(Path(d),args.full)
