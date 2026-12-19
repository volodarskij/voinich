"""One sign may be empty, or internal o has its own output inside e(o)dy."""
from folio import *
import subprocess,tempfile,gzip
MODES=['none','q','o','k','e','ee','d','y','X','skipX']
def compile_solver(folder):
    exe=folder/'variants'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-o',exe,B/'variants.cpp'],check=True)
    return exe
def run(exe,c):
    out=exe.parent/'variants.out'
    subprocess.run([exe,out,exe.parent/'full.out'],input='\n'.join(sorted(c))+'\n',text=True,check=True)
    for line in out.read_text().splitlines():
        m,g,t,n,*v=line.split();g,t,n=map(int,(g,t,n))
        if n:
            key={x:'' if s=='-' else s for x,s in zip(SIG+['X'],v)}
            if m not in ('X','skipX'):assert key['X']==key['o']
            if m=='skipX':assert not key['X']
            else:assert bool(key['X'])==(m!='o')
            assert all(bool(key[x])==(m!=x) for x in SIG),(line,key)
            readings=[dec(w.replace('ody','Xdy'),key) for w in ORDER+LOCAL]
            assert all(w in c for w in readings[:7])
            if g in (1,3):assert readings[7] in c
            if g in (2,3):assert readings[8] in c
            if g==3:assert all(w in c for w in readings)
            if t==1:assert key['e']!=key['ee']
            if t==2:assert len(set(key.values()))==(8 if m in ('X','skipX') else 7)
            if t==3:assert len(set(readings[:8]))==8
        yield [m,['seven','plus_keody','plus_kedy','all16'][g],['any','e_diff','distinct_signs','distinct_8_words'][t],n,*v]
def main():
    c=banks()
    with tempfile.TemporaryDirectory() as name:
        rows=list(run(compile_solver(Path(name)),c))
        keys=sorted(row.split() for row in (Path(name)/'full.out').read_text().splitlines())
        assert len(set(map(tuple,keys)))==len(keys)
        for m,*v in keys:
            key={x:'' if s=='-' else s for x,s in zip(SIG+['X'],v)}
            assert all(dec(w.replace('ody','Xdy'),key) in c for w in ORDER+LOCAL)
        with gzip.GzipFile(filename=str(B/'local_keys.txt.gz'),mode='wb',mtime=0) as f:
            f.write(('\n'.join(' '.join(t) for t in keys)+'\n').encode())
    write('variants.tsv','variant test restrictions n '+' '.join(SIG+['X']),rows)
    assert rows[0][3]==1 and rows[4][3]==0
if __name__=='__main__':main()
