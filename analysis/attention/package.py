from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
TITLE='Войнич_внимание'

def files():
    for path in sorted(HERE.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc','.log'):
            yield path
    for name in ('stage30/iv.py','stage30/refs/NOTICE.md','stage27/IT2a-n.txt','reverse/corpus.py','reverse/neural/model.py',
             'paragraphs/levels.py','paragraphs/infer.py','paragraphs/alignment/pairs.tsv'):
        yield BASE/'analysis'/name
    for name in ['agreement','states','profiles','sequences','scores']:
        yield BASE/'analysis/paragraphs/results'/(name+'.tsv')
    for ed in ('ZL','IT'):
        yield BASE/f'analysis/reverse/neural/weights/{ed}_0.pt'
        for seed in [119,531,853]:
            yield BASE/f'analysis/paragraphs/net/{ed}_0_chain4_{seed}.npz'
    yield BASE/'data/ZL3b-n.txt'

def bundle():
    target=BASE/(TITLE+'.zip')
    entries=[]
    with ZipFile(target,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
        for p in (BASE/(TITLE+'.md'),BASE/(TITLE+'.html'),*files()):
            name=p.relative_to(BASE).as_posix()
            raw=p.read_bytes()
            z.writestr(name,raw)
            entries.append(hashlib.sha256(raw).hexdigest()+'  '+name+'\n')
        z.writestr('SHA256SUMS',''.join(entries))
    with ZipFile(target) as z:
        assert len(set(z.namelist()))==len(entries)+1 and z.testzip() is None
    print(target.name,target.stat().st_size,len(entries),'entries plus SHA256SUMS')
if __name__=='__main__':bundle()
