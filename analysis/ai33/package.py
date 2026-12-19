"""Pack only this branch and the sources actually used. Run from anywhere."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
base=Path(__file__).resolve().parent
root=base.parents[1]
def collect():
    files={p for p in base.rglob('*') if p.is_file() and '__pycache__' not in p.parts and not any(x.startswith('.') for x in p.relative_to(base).parts)}
    files.add(root/'Войнич_модели_ИИ.md')
    for s in ('analysis/stage30/design.md','analysis/stage30/refs/NOTICE.md','analysis/stage30/refs/explorer.zip','analysis/stage31/iv.py'):
        files.add(root/s)
    for line in (base/'visual/sources.sha256').read_text().splitlines():
        files.add(root/line.split()[1])
    for name in 'welsh norwegian finnish portuguese swedish polish english german french italian spanish'.split():
        files.add(root/'data/ref'/(name+'.txt'))
    return sorted(files)

if __name__=='__main__':
    dest=root/'Войнич_модели_ИИ.zip'
    manifest=[]
    with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for path in collect():
            name=path.relative_to(root).as_posix()
            raw=path.read_bytes()
            z.write(path,name)
            manifest.append(sha256(raw).hexdigest()+'  '+name+'\n')
        z.writestr('SHA256SUMS',''.join(manifest))
    with ZipFile(dest) as z:assert z.testzip() is None
    print(dest,len(manifest),'files',dest.stat().st_size,'bytes')
