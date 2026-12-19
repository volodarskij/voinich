"""Portable snapshot of this experiment, with the frozen dependencies it actually reads."""
from pathlib import Path
import hashlib
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
TITLE = 'Войнич_сообщения'

def files():
    for path in sorted(HERE.rglob('*')):
        if path.is_file() and path.suffix in {
            '.py', '.txt', '.tsv', '.md', '.json', '.jsonl', '.sha256', '.bin', '.template'
        } and '__pycache__' not in path.parts and path.name != 'toy.jsonl':
            yield path
    for name in ['stage30/iv.py','stage30/refs/NOTICE.md','stage27/IT2a-n.txt',
                 'reverse/probe.py','reverse/corpus.py','reverse/neural/model.py',
                 'reverse/engine/mix.py','ai33/scribe/prepare.py','memory/sequence/inputs.py',
                 'memory/sequence/models.py','memory/sequence/train.py']:
        yield BASE/'analysis'/name
    for fold in (0,1):
        yield BASE/f'analysis/reverse/neural/weights/ZL_{fold}.pt'
    for family in ['rnn','lstm','mamba']:
        for seed in [34,97]:
            yield BASE/f'analysis/memory/sequence/ZL/weights/{family}_{seed}_0.pt'
    yield BASE/'data/ZL3b-n.txt'
    yield BASE/(TITLE+'.html')

def main():
    dst=BASE/(TITLE+'.zip')
    checks=[]
    with ZipFile(dst,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
        for p in [BASE/(TITLE+'.md'),*files()]:
            rel=p.relative_to(BASE).as_posix()
            data=p.read_bytes()
            checks.append(hashlib.sha256(data).hexdigest()+'  '+rel+'\n')
            z.writestr(rel,data)
        z.writestr('SHA256SUMS',''.join(checks).encode())
    with ZipFile(dst) as z:
        assert len(z.namelist())==len(set(z.namelist())) and z.testzip() is None
    print(dst,dst.stat().st_size,len(checks),'files plus SHA256SUMS')

if __name__=='__main__':
    main()
