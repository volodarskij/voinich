from pathlib import Path
import hashlib,zipfile
D=Path(__file__).resolve().parent
BASE=D.parents[1]
TITLE='Войнич_ГНС'
def files():
    yield D.parent/'experts/requirements.txt'
    yield D.parent/'stage30/refs/NOTICE.md'
    for ed in ['ZL','IT']:
        for part in ['train','test']:yield D.parent/f'experts/data/{ed}_{part}_gold.tsv'
    for s in ['nodes','similar','all_pairs']:yield D.parent/f'lingraph/out/{s}.tsv'
    for p in sorted(D.rglob('*')):
        if p.is_file() and p.suffix in ('.md','.tsv','.npz','.py','.pt','.html','.sha256','.graphml'):yield p
def package():
    path=BASE/f'{TITLE}.zip'
    hashes=[]
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in (BASE/f'{TITLE}.md',BASE/f'{TITLE}.html',*files()):
            name=p.relative_to(BASE).as_posix()
            v=p.read_bytes();z.writestr(name,v)
            hashes.append(hashlib.sha256(v).hexdigest()+'  '+name+'\n')
        z.writestr('SHA256SUMS',''.join(hashes))
    with zipfile.ZipFile(path) as z:assert len(set(z.namelist()))==len(hashes)+1 and z.testzip() is None
    print(path.name,len(hashes),'files plus manifest',path.stat().st_size)
if __name__=='__main__':package()
