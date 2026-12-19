"""Standard-library direct check or full isolated reconstruction."""
from package import D,BASE,TITLE,files
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import argparse,os,csv,hashlib,shutil,subprocess,sys,math

def rows(path):
    with open(D/(path+'.tsv')) as f:return list(csv.DictReader(f,delimiter='\t'))

def indexed(p):
    data=rows(p)
    ans={r['id']:r for r in data}
    assert len(data)==len(ans)
    return ans

def check():
    for folder in (D,D/'validation',D/'baselines',D/'align'):
        for p in folder.glob('*.sha256'):
            for line in p.read_text().splitlines():
                h,name=line.split('  ',1)
                assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==h,name
    for stage in ['text','models']:
        for row in rows('align/inputs_'+stage):
            assert hashlib.sha256((D/row['path']).read_bytes()).hexdigest()==row['sha256']
    for ed in ['ZL','IT','toy']:
        ss=indexed('data/'+ed+'_test')
        gg=indexed('data/'+ed+'_gold')
        rr=indexed('out/'+ed)
        ids=list(ss)
        assert ids==list(gg)==list(rr) and len(ss)==dict(ZL=886,IT=1054,toy=192)[ed]
        if ed!='toy':
            train=indexed('data/'+ed+'_train')
            assert not {k.split('.')[0] for k in train}&{k.split('.')[0] for k in ss}
        for mode in (['hidden'] if ed=='toy' else ['hidden','large','open','hybrid']):
            mm=rr if mode=='hidden' else indexed('out/'+ed+'_'+mode)
            a=b=c=d=e=f=0
            for key in ids:
                s=ss[key]['text'];r=mm[key]; w=gg[key]['words'].split()
                assert s==''.join(w)
                p=list(map(float,r['prob'].split()))
                assert len(p)==len(s)-1 and 0<=min(p)<=max(p)<=1
                assert r['mask']==''.join(str(int(v>=.5)) for v in p)
                cuts={j+1 for j,t in enumerate(r['mask']) if t=='1'}
                gold={sum(map(len,w[:j])) for j in range(1,len(w))}
                a+=len(cuts);b+=len(gold);c+=len(cuts&gold)
                d+=int(cuts==gold)
                e+=len(s)
                t=sorted({0,*cuts,len(s)})
                u=sorted({0,*gold,len(s)})
                f+=len(set(zip(t,t[1:]))&set(zip(u,u[1:])))
            stat=next(r for r in rows('out/accuracy') if r['ed']==ed and r['method']==mode and r['scope']=='all')
            assert [int(stat[k]) for k in ('pred','gold','hits','lines_correct','units_correct')]==[a,b,c,d,f]
            assert abs(float(stat['f1'])-2*c/(a+b))<1e-10
        for r in rows('out/prediction'):
            if r['ed']!=ed:continue
            k=r['method']
            table=rr if k in ['hidden','em'] else indexed('out/'+ed+'_'+k)
            bits=math.fsum(float(table[i]['em_bits' if k=='em' else 'bits']) for i in ids)
            assert abs(bits/e-float(r['bpc']))<1e-10
    print('Verified row keys, hashes, masks, boundary, exact-word and prediction metrics.',flush=True)

def replay(dest,opt):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    root=dest/'analysis/blindcuts'
    original=list(files())
    for p in original:
        dst=dest/p.relative_to(BASE)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if p.parent.name in ('data','out','align','baselines') and p.suffix=='.tsv':continue
        if p.parent==D/'validation' and p.name in ['matched.tsv','effects.tsv','sides.tsv']:continue
        if opt.retrain and p.suffix=='.pt':continue
        shutil.copyfile(p,dst)
    def run(cmd):
        print('Running',cmd,flush=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],env=env,cwd=root,check=True)
    for cmd in ('prepare.py','toy.py','align/run.py text'):run(cmd)
    configs=[f'{ed} {m}' for m in ['hidden','char','wide','large','hybrid'] for ed in ['ZL','IT']]
    with ThreadPoolExecutor(max_workers=opt.jobs) as pool:
        control=pool.submit(run,'baselines/run.py')
        if opt.retrain:
            commands=['model.py '+v for v in configs]+['model.py toy hidden 173']
            commands+=[f'renewal.py {ed} {seed}' for ed in ['ZL','IT'] for seed in [173,521,937]]
            list(pool.map(run,commands))
        commands=['infer.py '+v for v in configs+['toy hidden']]+['renewal.py ZL','renewal.py IT','test_model.py','check_open.py']
        list(pool.map(run,commands))
        control.result()
        list(pool.map(run,['assess.py','capacity.py','compare_open.py','align/run.py models','validation/run.py']))
    for cmd in ('validation/verify.py','verify.py','viewer.py'):run(cmd)
    for p in original:
        if p.is_relative_to(D):assert p.read_bytes()==(dest/p.relative_to(BASE)).read_bytes(),p.name
    assert (BASE/(TITLE+'.html')).read_bytes()==(dest/(TITLE+'.html')).read_bytes()
    print('All files reproduced in isolation, including the interactive viewer.')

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
