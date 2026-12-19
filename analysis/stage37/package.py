from iv import *
import zipfile,hashlib
inputs=['ЭТАП_%d.md'%n for n in (37,36,35,34,33,32,31,30,29,27)]+['ГИПОТЕЗЫ_реестр.md','analysis/stage28/colab/RESULTS.md',
'analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt','analysis/stage30/refs/explorer.zip','analysis/stage30/refs/NOTICE.md', 'analysis/stage29/README.md']
inputs.append("analysis/stage35/history/sources.tsv")
inputs += [str(p.relative_to(ROOT))for p in sorted((B.parent/"stage35/history/raw").glob("*.xml.gz"))]
files=[ROOT/x for x in inputs]+[f for f in sorted(B.rglob('*')) if f.is_file() and not set(f.relative_to(B).parts)&{'__pycache__','cache','.venv'} and f.suffix not in ('.pyc','.part')]
out=ROOT/'Войнич_этап_37.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 sums=[]
 for f in files:
  rel=f.relative_to(ROOT).as_posix();v=f.read_bytes()
  z.writestr(rel,v)
  sums.append(hashlib.sha256(v).hexdigest()+'  '+rel)
 z.writestr('SHA256SUMS','\n'.join(sums)+'\n')
print(len(sums),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),out)
