from corpus import *
import zipfile,hashlib
TITLE='Войнич_граф'
def sources():
    yield D.parent/'blindcuts/model.py'
    yield EX/'network.py'
    yield EX/'requirements.txt'
    yield D.parent/'stage30/refs/NOTICE.md'
    for ed in EDS:
        for part in ('train','test'):yield EX/f'data/{ed}_{part}_gold.tsv'
        for way in ('fwd','rev'):
            for mode in ('moe','dense'):
                for seed in SEEDS:yield EX/f'net/{ed}_{way}_{mode}_{seed}.pt'
def files():
    yield from sources()
    for f in sorted(D.rglob('*')):
        if f.is_file() and f.suffix in ('.md','.py','.tsv','.npz','.graphml','.sha256','.html'):yield f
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
