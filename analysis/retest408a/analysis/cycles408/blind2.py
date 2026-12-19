"""Constrain the exact cover to a common spelling on both duplicate panels."""
from blind_run import *
from concurrent.futures import ThreadPoolExecutor
levels=['shared','distinct','alphabet','single']
def common(x,y,n):
    sets=[]
    for s in [x,y]:
        words={s[i:i+m] for m in range((n+1)//2,n+1) for i in range(len(s)-m+1) if '?' not in s[i:i+m]}
        sets.append(words)
    vals=sorted(sets[0]&sets[1])
    return '?'.join(vals) or '?'
def solve2(cases):
    tar=targets('notes')
    lines=[]
    for u in cases:
        row=u['train'].copy()
        for i in range(1,3):row[i]=common(row[i],u['test'][i-1],len(tar[i]))
        lines.append(' '.join([u['id']]+row))
    with tempfile.TemporaryDirectory() as t:
        exe=t+'/fit2'
        subprocess.run(['g++','-O3','-march=native','-std=c++17','-fopenmp',str(B/'same.cpp'),'-o',exe],check=True)
        def run(i):
            data=' '.join(tar)+'\n'+'\n'.join(lines[i:i+4])+'\n'
            result=subprocess.run([exe],input=data,text=True,capture_output=True,check=True)
            print('series',i+1,min(i+4,len(cases)),flush=True)
            return result.stdout.splitlines()
        with ThreadPoolExecutor(max_workers=2) as pool:
            solved=[line for values in pool.map(run,range(0,len(cases),4)) for line in values]
    records=[]
    for u,line in zip(cases,solved,strict=True):
        ident,*q=line.split('\t');assert ident==u['id'] and len(q)==8
        nums=list(map(int,q[::2]))
        assert all(a>=b for a,b in zip(nums,nums[1:]))
        for step,n,r in zip(levels,nums,q[1::2]):
            k=dict(s.split('=') for s in r.split())
            answer=' '.join(''.join(k.get(c,'?') for c in seq) for seq in u['mystery'].split())
            records.append(dict(id=ident,step=step,count=n,fixed=k,answer=answer))
    return records
def execute(new):
    d=B/('challenge2' if new else 'challenge')
    part='' if new else 'extra_'
    cases=[json.loads(line) for line in (d/'puzzles.jsonl').read_text().splitlines()]
    result=solve2(cases)
    (d/(part+'predictions.jsonl')).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in result))
    (d/(part+'commit.sha256')).write_text(''.join(hashlib.sha256((d/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ['puzzles.jsonl',part+'predictions.jsonl']))
def control():
    cases=[]
    for ed in FILES:
        allseq=sequences(data(ed),True,False)
        panel={p:'?'.join(s for a,j,s in allseq[SIG[p]] if a.split('.')[0]==p) for p in SIG}
        cases.append(dict(id=ed,train=[panel[q.split()[0]] for q in PAGES],test=[panel[p] for p in ('f71r','f72r1')],mystery=''))
    records=solve2(cases)
    write('blind2_real.tsv','edition step tables common_values',((r['id'],r['step'],r['count'],len(r['fixed'])) for r in records))
if __name__=='__main__':
    if '--prepare' in sys.argv:
        from blind_make import make
        make(True)
    elif '--evaluate' in sys.argv:
        from blind_grade import verified
        verified('challenge2','blind2',144,4)
        verified('challenge','recheck',120,4,'extra_')
    else:
        execute(True)
        execute(False)
        control()
