from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
b=Path(__file__).resolve().parent
r=b.parents[1]
def package():
    path=r/'Войнич_этап_40.zip'
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for p in sorted(b.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:z.write(p,p.relative_to(r))
        for name in ('ЭТАП_40.md','ЭТАП_39.md','analysis/stage35/iv.py','analysis/stage35/source.py','analysis/stage30/refs/NOTICE.md','analysis/stage30/refs/explorer.zip','analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt'):z.write(r/name,name)
    with ZipFile(path) as z:assert z.testzip() is None
    print(path,path.stat().st_size)
if __name__=='__main__':package()
