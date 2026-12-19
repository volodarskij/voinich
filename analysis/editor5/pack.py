"""Write only this project's research assets. Optional --stage creates a clean local test."""
from sources import *
from reproduce import RETAIN
import sys,tempfile,shutil
ARCHIVE=ROOT/'Войнич_редактор.zip'
def select():
    paths=[ZL,EX,EX.parent/'NOTICE.md',ROOT/'analysis/stage27/IT2a-n.txt']
    paths+=[BASE/'requirements.txt',BASE/'design.sha256',BASE/'output.sha256']
    paths+=list(BASE.glob('*.py'))+list(BASE.glob('*.md'))+list(IN.glob('*.npz'))+list(IN.glob('*.tsv'))
    paths+=list(OUT.glob('*.tsv'))+list((BASE/'atlas').glob('*.html'))+list((BASE/'atlas/yale').glob('*.jpg'))
    if (ROOT/'Войнич_редактор.md').exists():paths.append(ROOT/'Войнич_редактор.md')
    paths+=[BASE/'blind'/'form.html',BASE/'blind'/'sample.tsv',ROOT/'Войнич_сравнить_почерки.html']
    paths+=list((BASE/'blind').glob('*.jpg'))
    paths+=list((BASE/'plate').glob('*.html'))+list((BASE/'plate').glob('*.jpg'))
    if (ROOT/'Войнич_четыре_слова.pdf').exists():paths.append(ROOT/'Войнич_четыре_слова.pdf')
    return sorted(set(paths))
def stage():
    root=Path(tempfile.mkdtemp(prefix='e5-cold-'))/'voinich'
    for f in select():
        if f.parent==OUT and f.stem not in RETAIN:continue
        d=root/f.relative_to(ROOT);d.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,d)
    return root/BASE.relative_to(ROOT)
def pack():
    paths=select()
    assert ROOT/'Войнич_редактор.md'in paths
    entries=[f.relative_to(ROOT).as_posix()for f in paths]
    assert all(not n.startswith('/')and '..'not in n.split('/')for n in entries)
    sums='\n'.join(sha(f)+'  '+e for f,e in zip(paths,entries))+'\n'
    tmp=ARCHIVE.with_suffix('.partial')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for f,e in zip(paths,entries):
            z.write(f,e,compress_type=zipfile.ZIP_STORED if f.suffix in ('.npz','.zip','.jpg') else zipfile.ZIP_DEFLATED)
        z.writestr('CONTENTS.sha256',sums)
    with zipfile.ZipFile(tmp)as z:
        assert z.testzip() is None
        for line in z.read('CONTENTS.sha256').decode().splitlines():
            target,n=line.split('  ',1)
            assert hashlib.sha256(z.read(n)).hexdigest()==target
    tmp.replace(ARCHIVE)
    print(ARCHIVE.name,len(entries)+1,ARCHIVE.stat().st_size,sha(ARCHIVE))
if __name__=='__main__':
    if '--stage'in sys.argv:print(stage())
    else:pack()
