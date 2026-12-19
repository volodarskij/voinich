"""Fast independent checks followed optionally by a replay from a temporary copy."""
from package import HERE,BASE,TITLE,files
from tempfile import TemporaryDirectory
import hashlib,shutil,csv,sys,math,json,subprocess,os,argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

def read(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))

def quick():
    for folder in (HERE,HERE/'links',HERE/'slots',HERE/'motifs',HERE/'direction'):
        for p in folder.iterdir():
            if p.suffix!='.sha256' and p.name!='SHA256SUMS':continue
            base=BASE if folder.name=='slots' else folder
            for line in p.read_text().splitlines():
                h,fn=line.split('  ',1)
                assert hashlib.sha256((base/fn).read_bytes()).hexdigest()==h,fn
    for ed in ['ZL','IT','copy','iid']:
        data=json.loads((HERE/'data'/f'{ed}.json').read_text())
        rows=read(HERE/'out'/f'{ed}.tsv')
        key=lambda r:(r['page'],int(r['para']))
        obs={key(r):r for r in data}
        assert len(rows)==len(set(map(key,rows)))==262 and len(obs)==285
        assert set(map(key,rows))=={k for k in obs if k[1]>1}
        counts=Counter(r['leaf'] for r in rows)
        assert len(counts)==12
        for r in rows:
            assert r['leaf']==r['page'][:-1] and int(r['n_train'])+counts[r['leaf']]==262
            a=list(map(float,r['attn'].split()))
            assert len(a)==int(r['para'])-1 and min(a)>=0 and abs(sum(a)-1)<1e-6
            assert bool(r['shuffle'])==(len(a)>=3)
            for f in r:
                if not f.startswith('p_'):continue
                q=list(map(float,r[f].split()))
                assert len(q)==4 and min(q)>0 and abs(sum(q)-1)<1e-7
                for field,t in [('emit',''),('first','start_')]:
                    y=obs[key(r)][field]
                    value=math.log2(sum(p*math.exp(e) for p,e in zip(q,y)))
                    assert abs(value-float(r[t+f[2:]]))<1e-9
        for s in read(HERE/'out/contrasts.tsv'):
            if s['case']!=ed:continue
            t='' if s['scope']=='whole' else 'start_'
            diffs=[float(r[t+s['a']])-float(r[t+s['b']]) for r in rows if r[t+s['b']]]
            assert len(diffs)==int(s['n']) and abs(math.fsum(diffs)/len(diffs)-float(s['per_target']))<1e-10
        if ed in ['ZL','IT']:
            src=HERE.parent/'paragraphs/results'
            scores={key(r):r for r in read(src/'scores.tsv') if r['ed']==ed and r['q']=='T'}
            assert len(scores)==285
            for r in rows:
                assert abs(float(scores[key(r)]['chain'])-float(r['base'])+float(r['hmm']))<2e-5
            seq={r['page']:r for r in read(src/'sequences.tsv') if r['q']=='T'}
            for (p,n),r in obs.items():
                label=str(r['label']) if ed=='ZL' else '1342'[r['label']-1]
                assert label==seq[p]['ZL' if ed=='ZL' else 'IT_aligned'].split()[n-1]
            pairs=read(HERE/'direction'/f'{ed}.tsv')
            by=Counter((r['a'],r['b']) for r in pairs if r['d']=='1')
            leaf=Counter((r['leaf'],r['a'],r['b']) for r in pairs if r['d']=='1')
            for r in pairs:
                a,b=r['a'],r['b']
                assert int(r['n_ab'])==by[a,b]-leaf[r['leaf'],a,b]
                assert int(r['n_ba'])==by[b,a]-leaf[r['leaf'],b,a]
                assert int(r['seen'])==int(int(r['n_ab'])+int(r['n_ba'])>0)
            outside=read(HERE/'direction'/f'{ed}_check.tsv')
            old=[r for r in pairs if r['d']=='1' and r['seen']=='0']
            new=[r for r in outside if r['source']=='T']
            for r,s in zip(old,new,strict=True):
                assert (r['line'],r['slot'])==(s['line'],s['slot'])
                assert abs(float(r['joint'])-float(s['joint']))<1e-12
            for s in read(HERE/'direction/diagnosis.tsv'):
                if s['ed']!=ed or s['group']!='all':continue
                p=[float(r[s['model']]) for r in outside if r['source']==s['train']]
                assert len(p)==int(s['n'])
                assert abs(sum(.5 if abs(x-.5)<1e-12 else int(x>.5) for x in p)/len(p)-float(s['acc']))<1e-9
    print('Verified hashes, predictions, pairs, masks of eligible observations and summary scores.',flush=True)

def replay(dest,retrain):
    for p in files():
        target=dest/p.relative_to(BASE)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
    d=dest/'analysis/attention'
    for folder in ('motifs','slots','links','direction','out','data')+ (('net',) if retrain else ()):
        for path in (d/folder).iterdir():
            if path.suffix in ('.tsv','.json','.pt'):path.unlink()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    def task(cmd):
        print('Running',cmd,flush=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],env=env,cwd=d,check=True)
    def series(cmds):
        for cmd in cmds:task(cmd)
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts=[pool.submit(series,cmds) for cmds in (
            ['motifs/motifs.py'],['links/links.py','links/verify.py'],
            ['slots/test_slots.py','slots/diagnostics.py','slots/check.py'],
            ['direction/predict.py','direction/diagnose.py','direction/strict.py'])]
        task('study.py prepare')
        if retrain:parts.extend(pool.submit(task,'study.py '+ed) for ed in ('ZL','IT','copy','iid'))
        for job in parts:job.result()
    series(['check_model.py','assess.py','verify.py','viewer.py'])
    for p in files():
        if p.is_relative_to(HERE):assert p.read_bytes()==(dest/p.relative_to(BASE)).read_bytes(),p.name
    assert (BASE/(TITLE+'.html')).read_bytes()==(dest/(TITLE+'.html')).read_bytes()
    print('Temporary replay matched, including viewer and every table.',flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Use Python without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--retrain',action='store_true')
    opt=ap.parse_args()
    quick()
    if opt.full or opt.retrain:
        with TemporaryDirectory() as temp:replay(type(BASE)(temp),opt.retrain)
