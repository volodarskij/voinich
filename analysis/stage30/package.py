"""Package only this stage and its actual source material, preserving relative input paths."""
from iv import B,ROOT
import hashlib,zipfile
inputs=['ЭТАП_30.md','ЭТАП_29.md','ЭТАП_27.md','ГИПОТЕЗЫ_реестр.md','analysis/stage28/colab/RESULTS.md',
'analysis/stage27/IT2a-n.txt','data/ZL3b-n.txt','analysis/corpus.json','analysis/labels.json','analysis/extract_labels.py','analysis/labels_analysis.py']
inputs+=['analysis/stage27/anchors/'+f for f in ('matches.tsv','image_pairs.tsv','holdout_pairs.tsv','protocol.md')]
files=[ROOT/x for x in inputs]+[f for f in sorted(B.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ('.pyc','.part')]
out=ROOT/'Войнич_этап_30.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 sums=[]
 for f in files:
  rel=f.relative_to(ROOT).as_posix();v=f.read_bytes()
  z.writestr(rel,v)
  sums.append(hashlib.sha256(v).hexdigest()+'  '+rel)
 z.writestr('SHA256SUMS','\n'.join(sums)+'\n')
print(len(sums),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),out)
