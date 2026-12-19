"""Portable archive, including the original generator and transcriptions needed to check the weights."""
from pathlib import Path
import hashlib
from zipfile import ZipFile,ZIP_DEFLATED
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
TITLE='Войнич_восстановление'
def files():
    for path in sorted(HERE.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':
            yield path
    for name in ('stage30/iv.py','stage30/refs/NOTICE.md','stage27/IT2a-n.txt','reverse/corpus.py',
            'reverse/neural/model.py','hidden/protocol.md','hidden/writer/generate.py','hidden/reader/decode.py',
            'hidden/private/truth.tsv','hidden/private/phrases.txt','hidden/private/novel.txt'):
        yield BASE/'analysis'/name
    for ed in ('ZL','IT'):
        for fold in range(4):yield BASE/f'analysis/reverse/neural/weights/{ed}_{fold}.pt'
    yield BASE/'data/ZL3b-n.txt'
    yield BASE/(TITLE+'.html')

def main():
    dst=BASE/(TITLE+'.zip')
    checks=[]
    with ZipFile(dst,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
        for path in [BASE/(TITLE+'.md'),*files()]:
            rel=path.relative_to(BASE).as_posix()
            data=path.read_bytes()
            checks.append(hashlib.sha256(data).hexdigest()+'  '+rel+'\n')
            z.writestr(rel,data)
        z.writestr('SHA256SUMS',''.join(checks).encode())
    with ZipFile(dst) as z:
        assert len(z.namelist())==len(set(z.namelist())) and z.testzip() is None
    print(dst,dst.stat().st_size,len(checks),'files plus SHA256SUMS')

if __name__=='__main__':main()
