"""Only public challenges enter this solver. Solve before loading the answer file.
blind_disk.py contains the original equivalent disk-based enumeration.
"""
from names import *
import subprocess,os,json,tempfile,hashlib,sys
def solve(inp,out):
    tests=[json.loads(line) for line in Path(inp).read_text().splitlines()]
    names=targets('notes')
    payload=[]
    for case in tests:
        assert set(case)=={'id','train','test','mystery'}
        assert len(case['train'])==10 and len(case['test'])==2
        payload.append(' '.join([case['id']]+case['train']+case['test']))
    with tempfile.TemporaryDirectory() as t:
        exe=t+'/fit'
        subprocess.run(['g++','-O3','-march=native','-std=c++17','-fopenmp',str(B/'fastblind.cpp'),'-o',exe],check=True)
        from concurrent.futures import ThreadPoolExecutor
        def execute(i):
            data=' '.join(names)+'\n'+'\n'.join(payload[i:i+4])+'\n'
            run=subprocess.run([exe],input=data,text=True,stdout=subprocess.PIPE,check=True)
            print('series',i+1,min(i+4,len(tests)),flush=True)
            return run.stdout.splitlines()
        with ThreadPoolExecutor(max_workers=2) as pool:
            solved=[line for values in pool.map(execute,range(0,len(tests),4)) for line in values]
    records=[]
    for case,result in zip(tests,solved,strict=True):
        ident,n,k,m,v=result.split('\t')
        assert ident==case['id'] and int(n)>=int(m)>=0
        for step,nt,s in [('ten',n,k),('ten_plus_two',m,v)]:
            fixed=dict(part.split('=') for part in s.split())
            answer=' '.join(''.join(fixed.get(c,'?') for c in word) for word in case['mystery'].split())
            records.append(dict(id=ident,step=step,count=int(nt),fixed=fixed,answer=answer))
    Path(out).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in records))
    return records
def real():
    tests=[]
    for ed in FILES:
        d=data(ed)
        allseq=sequences(d,True,False)
        panel={p:'?'.join(s for a,j,s in allseq[SIG[p]] if a.split('.')[0]==p) for p in SIG}
        for i,j in product(range(2),repeat=2):
            picked=[q.split()[{1:i,2:j}.get(k,0)] for k,q in enumerate(PAGES)]
            held=[p for p in SIG if p not in picked]
            tests.append(dict(id=ed+'_'+'.'.join(held),train=[panel[p] for p in picked],test=[panel[p] for p in held],mystery=''))
    with tempfile.TemporaryDirectory() as t:
        inp=Path(t)/'tasks';inp.write_text(''.join(json.dumps(r)+'\n' for r in tests))
        records=solve(inp,Path(t)/'answers')
    write('blind_real.tsv','edition_hidden step tables common_values',((r['id'],r['step'],r['count'],len(r['fixed'])) for r in records))
def public():
    folder=B/'challenge'
    solve(folder/'puzzles.jsonl',folder/'predictions.jsonl')
    (folder/'commit.sha256').write_text(''.join(hashlib.sha256((folder/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ['puzzles.jsonl','predictions.jsonl']))
if __name__=='__main__':
    if '--real' in sys.argv:real()
    else:public()
