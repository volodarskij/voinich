"""Resumable pass. Each output is committed only after the subprocess exits successfully."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,time,json
P=Path(__file__).resolve().parent
def run(name,kind=11):
    t0=time.monotonic()
    stem=name+str(kind)
    seq=P/(name+'.txt')
    dest=P/'.parts'
    signature=hashlib.sha256(seq.read_bytes()+(P/'references.txt').read_bytes()+(P/'errors.cpp').read_bytes()+(P/'batch.py').read_bytes()).hexdigest()[:16]
    dest=dest/(signature+'_'+stem);dest.mkdir(exist_ok=True,parents=True)
    branches=[];groups=[];n=0;offset=0
    for i,line in enumerate((P/'references.txt').read_text().splitlines()):
        if n>480000:
            groups.append((offset,branches));offset=i;branches=[];n=0
        branches.append(line);n+=len(line)
    if branches:groups.append((offset,branches))
    total=[0]*4
    with tempfile.TemporaryDirectory() as td,(P/(stem+'.raw.tmp')).open('wb') as full:
        temp=Path(td)/'book.txt'
        for idx,(skip,items) in enumerate(groups):
            piece=dest/f'{idx:03d}.raw';info=piece.with_suffix('.stats')
            if not piece.exists():
                temp.write_text('\n'.join(items)+'\n')
                res=subprocess.run([P/'errors',seq,temp,str(kind),'29','29','35','47'],check=True,capture_output=True)
                info.write_bytes(res.stderr)
                result=[]
                for l in res.stdout.splitlines():
                    f=l.split();f[1]=str(int(f[1])+skip).encode();result.append(b' '.join(f)+b'\n')
                tmp=piece.with_suffix('.tmp');tmp.write_bytes(b''.join(result));tmp.replace(piece)
            full.write(piece.read_bytes())
            stats=list(map(int,info.read_text().split()[1::2]))
            total=[a+b for a,b in zip(total,stats[1:])]
            print(name,idx+1,len(groups),round(time.monotonic()-t0,1),*stats,flush=True)
    (P/(stem+'.raw.tmp')).replace(P/(stem+'.raw'))
    (P/(stem+'.stats')).write_text('q_windows %d source_windows %d pairs %d upper %d results %d\n'%tuple([stats[0]]+total))
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
