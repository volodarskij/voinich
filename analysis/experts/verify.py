"""Standard library checks, optional independent reconstruction in an empty directory."""
from package import BASE,D,files,TITLE
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,os,shutil,csv,subprocess,math,hashlib,argparse

def read(name):
    with (D/(name+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))

def check():
    for sha in D.rglob('*.sha256'):
        for line in sha.read_text().splitlines():
            h,n=line.split('  ',1)
            assert hashlib.sha256((sha.parent/n).read_bytes()).hexdigest()==h,n
    for row in read('agreement/inputs'):
        n=row['file']
        p=D.parent/'blindcuts/align' if n=='addresses.tsv' else D/('out' if n.endswith('.npz') else 'data')
        assert hashlib.sha256((p/n).read_bytes()).hexdigest()==row['sha256'],n
    for ed in ('ZL','IT'):
        train=read('data/'+ed+'_train')
        test=read('data/'+ed+'_test')
        ids=[s['id'] for s in test]
        pages={k.split('.')[0] for k in ids}
        assert len(set(ids))==len(ids) and len(pages)==23
        assert not pages & {s['id'].split('.')[0] for s in train}
        assert [len(train),len(test)]==([1758,886] if ed=='ZL' else [2135,1054])
        n=ng=ns=0
        for txt,r in zip(test,read('data/'+ed+'_test_gold'),strict=True):
            words=r['words'].split()
            assert r['id']==txt['id'] and ''.join(words)==txt['text'] and len(words)-1==len(r['cuts'])
            n+=len(txt['text'])
            ng+=len(r['cuts'])
            ns+=sum(len(s) for s in words[1:-1] if len(s)>=3)
        assert [n,ng,ns]==([46145,7910,35758] if ed=='ZL' else [55370,9330,43185])
        for r in read('out/cuts')+read('out/cuts_control'):
            if r['ed']!=ed:continue
            if r['scope']=='all':assert [int(r['n']),int(r['actual'])]==[n-len(ids),ng]
            assert abs(2*int(r['hits'])/(int(r['pred'])+int(r['actual']))-float(r['f1']))<1e-12
        for r in read('out/control'):
            if r['ed']!=ed or r['method']!='trained':continue
            a,=[t for t in read('probe/metrics') if t['edition']==ed and t['side']=='both' and t['seed']=='all' and t['k']==r['k']]
            for field,copy in [('accuracy','acc_gate'),('bits','bits_gate')]:assert abs(float(r[field])-float(a[copy]))<1e-8
        for d in ('fwd','rev'):
            lines=[t for t in read('out/lines') if t['ed']==ed and t['direction']==d]
            assert [r['id'] for r in lines]==ids
            for r in read('out/scores'):
                if (r['ed'],r['direction'],r['seed'])!=(ed,d,'mean'):continue
                b=math.fsum(float(t[r['method']]) for t in lines)/n
                assert abs(b-float(r['bpc']))<1e-10
            for seed in ('173','521','937'):
                def relevant(t):return (t['ed'],t['direction'],t['seed'])==(ed,d,seed)
                chosen=list(filter(relevant,read('out/chosen')))
                assert len({r['chosen'] for r in chosen})==3 and sum(int(r['n']) for r in chosen)==ns
                golden,=filter(relevant,read('out/classification'))
                rows=list(filter(relevant,read('out/roles')))
                for r in chosen:
                    rr=[s for s in rows if s['role']==r['role']]
                    assert abs(sum(float(s['weight']) for s in rr)-1)<1e-8
                    for a,b in [('most','weight'),('worst_removed','drop')]:
                        assert r[a]==max(rr,key=lambda s:float(s[b]))['expert']
                for a,b in [('observed','wins'),('expected','expected')]:
                    assert abs(float(golden[a])-sum(float(t[b]) for t in rows if t['mapped']=='1')/3)<1e-10
    print('Checks passed for input hashes, T, sign/word counts, prices, F1, assignments and probes.',flush=True)

def replay(dest,opt):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    root=dest/D.relative_to(BASE)
    original=list(files())
    for p in original:
        dst=dest/p.relative_to(BASE)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if p.is_relative_to(D) and (p.suffix in ('.npz','.tsv','.json') or (opt.retrain and p.suffix=='.pt')):continue
        shutil.copyfile(p,dst)
    def run(cmd):
        print('Running',cmd,flush=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],env=env,cwd=root,check=True)
    for cmd in ('make_data.py','roles/run.py prepare'):run(cmd)
    configs=[f'{ed} {d} {m}' for ed in ['ZL','IT'] for d in ['fwd','rev'] for m in ['moe','dense','fixed'] if d=='fwd' or m!='fixed']+['toy fwd moe']
    with ThreadPoolExecutor(max_workers=opt.jobs) as pool:
        if opt.retrain:list(pool.map(run,[f'network.py {v} {s}' for v in configs for s in [173,521,937]]))
        list(pool.map(run,['infer.py '+v for v in configs]+['agreement/check.py','probe/run.py --selftest','roles/test_run.py']))
        list(pool.map(run,['probe/run.py','controls.py','boundaries.py --control','analyze.py','boundaries.py','agreement/run.py','roles/run.py evaluate','test_model.py']))
    for cmd in ('verify.py','viewer.py'):run(cmd)
    for p in original:
        if p.is_relative_to(D):assert p.read_bytes()==(dest/p.relative_to(BASE)).read_bytes(),p.relative_to(D)
    assert (BASE/(TITLE+'.html')).read_bytes()==(dest/(TITLE+'.html')).read_bytes()
    print('All outputs and viewer reproduced byte for byte in isolation.')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--retrain',action='store_true')
    ap.add_argument('--jobs',type=int,default=3)
    opt=ap.parse_args()
    check()
    if opt.retrain or opt.full:
        with TemporaryDirectory() as td:replay(Path(td),opt)
