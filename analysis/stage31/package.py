from iv import *
import zipfile,hashlib
inputs=['ЭТАП_31.md','ЭТАП_30.md','ЭТАП_29.md','ЭТАП_27.md','ГИПОТЕЗЫ_реестр.md','analysis/stage28/colab/RESULTS.md',
'analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt','analysis/stage29/rings/targets.tsv','analysis/stage30/variant/links.tsv','analysis/stage30/refs/explorer.zip','analysis/stage30/refs/NOTICE.md','analysis/stage30/iv.py']
files=[ROOT/x for x in inputs]+[f for f in sorted(B.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ('.pyc','.part')]
out=ROOT/'Войнич_этап_31.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 sums=[]
 for f in files:
  rel=f.relative_to(ROOT).as_posix();v=f.read_bytes()
  z.writestr(rel,v)
  sums.append(hashlib.sha256(v).hexdigest()+'  '+rel)
 z.writestr('SHA256SUMS','\n'.join(sums)+'\n')
print(len(sums),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),out)
