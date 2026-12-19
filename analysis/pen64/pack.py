from pathlib import Path
import zipfile,hashlib
B=Path(__file__).resolve().parent
root=B.parents[1]
files=[root/'Войнич_перо.md',root/'data/ZL3b-n.txt',root/'analysis/stage27/IT2a-n.txt',
       root/'analysis/stage30/iv.py',root/'analysis/stage30/refs/explorer.zip',root/'analysis/stage30/refs/NOTICE.md',
       root/'analysis/stage38/originals.tsv']
files+=[root/f'analysis/stage38/cache/{f}.jpg' for f in ('f76r','f82r','f76v','f105r','f81r','f26r','f56r')]
files+=[p for p in sorted(B.rglob('*')) if p.is_file() and p.suffix not in ['.pyc'] and p.name not in ['outlog.txt','quiz.js','quiz.inc']]
with zipfile.ZipFile(root/'Войнич_перо.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    sums=''
    for p in files:
        name=p.relative_to(root).as_posix()
        sums+=hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n'
        z.write(p,name)
    z.writestr('PEN_SHA256SUMS',sums)
print(len(files),'files')
