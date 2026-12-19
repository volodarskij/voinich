"""Standard-library validation or isolated CPU replay including all models."""
from archive import *
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv,os,sys,argparse,tempfile,subprocess,shutil,itertools
def read(p):
    with open(D/(p+'.tsv'),encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def verify():
    for path in D.rglob('*.sha256'):
        for line in path.read_text().splitlines():
            h,n=line.split('  ',1)
            assert hashlib.sha256((path.parent/n).read_bytes()).hexdigest()==h,n
    words=[r['label'] for r in read('../lingraph/out/nodes')]
    assert words==[r['word'] for r in read('roles/nodes')]==sorted(set(words)) and len(words)==154
    vocab=set(words)
    true={(s['source'],s['target']) for s in read('../lingraph/out/similar')}
    assert len(true)==213
    p=read('recovery/pairs')
    assert len(p)==11781 and {(r['word_a'],r['word_b']) for r in p}==set(itertools.combinations(words,2))
    assert {(r['word_a'],r['word_b']) for r in p if r['actual']=='1'}==true
    for r in read('recovery/scores'):
        fold=[t for t in p if r['fold']==t['fold']]
        assert len(fold)==int(r['n']) and sum(int(t['actual']) for t in fold)==int(r['positives'])
        sort=sorted(fold,key=lambda t:-float(t[r['method']]))
        seen=hits=ap=tot20=totk=0
        for _,seq in itertools.groupby(sort,key=lambda t:float(t[r['method']])):
            group=list(seq);num=len(group);yes=sum(int(v['actual']) for v in group)
            assert all(seen+(num+1)/2==float(v[r['method']+'_rank']) for v in group)
            if yes:
                for j in range(num):
                    ap+=(yes/num)*(1+hits+j*(yes-1)/max(1,num-1))/(1+seen+j)
                    tot20+=yes/num*(seen+j<20)
                    totk+=yes/num*(seen+j<int(r['positives']))
            seen+=num;hits+=yes
        assert abs(tot20-float(r['top20']))<1e-10 and abs(totk-float(r['topK']))<1e-10
        assert abs(ap/hits-float(r['ap']))<1e-10
    for ed in ['ZL','IT']:
        def corpus(split):return {r['id']:r for r in read('../experts/data/'+ed+'_'+split+'_gold')}
        tr=corpus('train');tt=corpus('test')
        assert not {s.split('.')[0] for s in tr}&{s.split('.')[0] for s in tt}
        def pairs(book):
            a=Counter()
            for k,r in book.items():
                line=r['words'].split()
                for j,(l,h) in enumerate(zip(line,line[1:])):
                    if l in vocab and h in vocab:a[l,h]+=1
            return a
        a=pairs(tr);b=pairs(tt)
        v=[t for t in read('out/arcs') if t['ed']==ed]
        assert {(t['left'],t['right']):int(t['test']) for t in v}==dict(b)
        for t in v:
            pair=t['left'],t['right']
            assert a[pair]==int(t['train']) and a[pair[::-1]]==int(t['reverse'])
            assert len(t['addresses'].split())==b[pair]
            for addr in t['addresses'].split():
                key,j=addr.rstrip('?').split(':');i=int(j)-1
                assert tuple(tt[key]['words'].split()[i:i+2])==pair
                assert addr.endswith('?')==(tt[key]['cuts'][i]==',')
        for r in read('out/scores'):
            if r['ed']!=ed or r['unit']=='certain' or r['method'] in ('freq','pair','reference'):continue
            key=r['scope']+'_'+r['method']
            ranked=[(float(t[key]),int(t['test']) if r['unit']=='events' else 1) for t in v if t[key]]
            n=sum(c for rank,c in ranked)
            assert n==int(r['n'])
            for k in [1,10]:
                assert abs(sum(c for rank,c in ranked if rank<=k)/n-float(r['hit'+str(k)]))<1e-10
    print('Verified plans, vocabulary, hidden pairs, scores, ranks, all test arrows and addresses.',flush=True)
def replay(root,jobs,repeat):
    original=list(files())
    cwd=root/D.relative_to(BASE)
    for f in original:
        dest=root/f.relative_to(BASE)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if f.is_relative_to(D) and f.suffix in ('.tsv','.npz','.pt','.graphml'):continue
        shutil.copyfile(f,dest)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    def run(cmd):
        print('Running',cmd,flush=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],cwd=cwd,env=env,check=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run,['train.py ZL','train.py IT','reference/run.py','patterns/run.py']))
        list(pool.map(run,['tests.py','evaluate.py','patterns/check.py','roles/run.py',f'recovery/run.py {max(1,jobs-2)}']))
    for cmd in ['roles/residual.py','roles/check.py','audit.py','verify.py']:run(cmd)
    if repeat:run(f'recovery/repeat.py {jobs}')
    if (cwd/'viewer.py').is_file():
        run('viewer.py')
        assert (root/f'{TITLE}.html').read_bytes()==(BASE/f'{TITLE}.html').read_bytes()
    for p in original:
        if not repeat and p.name in ['repeated.tsv','repeated_folds.tsv']:continue
        assert (root/p.relative_to(BASE)).read_bytes()==p.read_bytes(),p.name
    print('Isolated reproduction passed, including all primary training runs. Repeated masks:',repeat)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--repeats',action='store_true')
    parser.add_argument('--jobs',type=int,default=3)
    opts=parser.parse_args()
    verify()
    if opts.full or opts.repeats:
        with tempfile.TemporaryDirectory() as tmp:replay(Path(tmp),opts.jobs,opts.repeats)
