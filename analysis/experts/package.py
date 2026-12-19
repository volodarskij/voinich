from pathlib import Path
import hashlib,zipfile
D=Path(__file__).resolve().parent
BASE=D.parents[1]
TITLE='Войнич_эксперты'
def files():
    for path in sorted(D.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.log','.pyc'):
            yield path
    for name in ['analysis/stage30/iv.py','analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt',
                 'analysis/stage30/refs/NOTICE.md','analysis/blindcuts/model.py',
                 'analysis/blindcuts/align/addresses.tsv','analysis/blindcuts/out/ZL_char.tsv',
                 'analysis/blindcuts/out/IT_char.tsv']:
        yield BASE/name

def package():
    dst=BASE/(TITLE+'.zip')
    checks=[]
    with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for path in (BASE/(TITLE+'.md'),BASE/(TITLE+'.html'),*files()):
            name=path.relative_to(BASE).as_posix()
            raw=path.read_bytes()
            z.writestr(name,raw)
            checks.append(hashlib.sha256(raw).hexdigest()+'  '+name+'\n')
        z.writestr('SHA256SUMS',''.join(checks))
    with zipfile.ZipFile(dst) as z:assert z.testzip() is None and len(set(z.namelist()))==len(checks)+1
    print(dst,dst.stat().st_size,len(checks),'files plus SHA256SUMS')
if __name__=='__main__':package()
