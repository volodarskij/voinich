from iv import *
import zipfile,hashlib,sys
def pack(out,files,raw=False):
 out=ROOT/out
 with zipfile.ZipFile(out,'w',zipfile.ZIP_STORED if raw else zipfile.ZIP_DEFLATED,compresslevel=None if raw else 5)as z:
  sums=[]
  for f in files:
   rel=f.relative_to(ROOT).as_posix()
   v=f.read_bytes();z.writestr(rel,v)
   sums.append(hashlib.sha256(v).hexdigest()+'  '+rel)
  z.writestr('SHA256-IMAGES'if raw else 'SHA256SUMS','\n'.join(sums)+'\n')
 with zipfile.ZipFile(out)as z:assert z.testzip()is None
 with out.open('rb') as f:print(len(sums),out.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest(),out)
if '--images'in sys.argv:
 # Repeated foldout panels are recreated with hard links by extras.py.
 from source import load
 names=[r['p']for r in load(B/'originals.tsv')]+[r['page']for r in load(B/'extra.tsv')]
 pack('Войнич_38_снимки.zip',[B/'cache'/(n+'.jpg')for n in names],True)
else:
 inputs=['ЭТАП_%d.md'%n for n in (38,37,36,35,34,33,32,31,30,29,27)]+['ГИПОТЕЗЫ_реестр.md','analysis/stage28/colab/RESULTS.md',
 'analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt','analysis/stage30/refs/explorer.zip','analysis/stage30/refs/NOTICE.md','analysis/stage29/README.md']
 inputs+=['analysis/stage35/history/'+s for s in ('sources.tsv','raw/w1.xml.gz','raw/wo2.xml.gz')]
 files=[ROOT/x for x in inputs]+[f for f in sorted(B.rglob('*'))if f.is_file()and not set(f.relative_to(B).parts)&{'__pycache__','cache','.venv'}and f.suffix not in('.pyc','.part')and f.name!='recomputed.npz']
 pack('Войнич_этап_38.zip',files)
