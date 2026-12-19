"""Build self-contained research archive, preserving input paths, without caches or executables."""
from iv import B, ROOT
from pathlib import Path
import hashlib,zipfile,os
def make():
    files=[ROOT/f for f in ['ЭТАП_29.md','ГИПОТЕЗЫ_реестр.md','ЭТАП_27.md','analysis/stage28/colab/RESULTS.md','analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt','data/ref/latin.txt']]
    files.extend(f for f in sorted(B.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix not in {'.so','.pyc'} and f.name not in {'sample.json','ZL.log','IT.log','LAT.log','NULL.log'})
    out=ROOT/'Войнич_этап_29.zip'
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        sums=[]
        for file in files:
            name=file.relative_to(ROOT).as_posix()
            data=file.read_bytes()
            z.writestr(name,data)
            sums.append(hashlib.sha256(data).hexdigest()+'  '+name)
        z.writestr('SHA256SUMS','\n'.join(sums)+'\n')
    print('Packed',len(files),'files in',out.name,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':make()
