"""Balanced batches with resumable, per-input versioned checkpoints."""
from pathlib import Path
import sys,os,math,csv,subprocess,tempfile,hashlib,time
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from core import ABC,ROOT,OUT,sha,seqfile,tsv,read_tsv
def run(v):
    start=time.monotonic()
    q=ROOT/'corpus'/(v+'.txt');lib=ROOT/'corpus/book.txt'
    seq=q.read_text().splitlines()
    costs=[len(a)*(1<<len(set(a))) for a in seq]
    n=max(1,math.ceil(sum(costs)/3e9));work=[0]*n;batches=[[] for _ in range(n)]
    for i in sorted(range(len(seq)),key=lambda i:-costs[i]):
        k=min(range(n),key=lambda j:work[j])
        work[k]+=costs[i];batches[k].append(i)
    tag=hashlib.sha256(''.join(sha(p) for p in (q,lib,D/'project.cpp',Path(__file__))).encode()).hexdigest()[:16]
    tmp=D/'.parts'/tag;tmp.mkdir(exist_ok=True,parents=True)
    records=[];stat=[0]*5
    for j,batch in enumerate(batches):
        f=tmp/f'{j:03}.tsv';log=f.with_suffix('.stats')
        if not (log.exists() and f.exists()):
            seqfile(tmp/'part.in',(seq[i] for i in batch))
            proc=subprocess.run([D/'project',lib,tmp/'part.in',f],env={**os.environ,'OMP_NUM_THREADS':os.environ.get('OMP_NUM_THREADS','3')},check=True,capture_output=True,text=True)
            data=list(map(int,proc.stdout.split()))
            assert len(data)==5
            log.write_text(proc.stdout)
        values=list(map(int,log.read_text().split()))
        hits=read_tsv(f);assert len(hits)==values[3]
        stat=[x+y for x,y in zip(stat[:4],values[:4])]+[max(stat[4],values[4])]
        for row in hits:
            row['segment']=batch[int(row['segment'])]
            records.append(list(row.values()))
        print(v,j+1,'/',n,'elapsed',round(time.monotonic()-start,1),'hits',stat[3],'longest',stat[4],flush=True)
    records.sort(key=lambda r:tuple(map(int,r[:6])))
    tsv(v+'.raw.tsv','segment direction first seed_end book pos length last known key',records)
    (OUT/(v+'.stats')).write_text(' '.join(map(str,stat))+'\n')
if __name__=='__main__':
    for v in sys.argv[1:]:run(v)
