from pathlib import Path
import zipfile
P=Path(__file__).resolve().parent
with zipfile.ZipFile(P.parent/'masked114.zip','w',zipfile.ZIP_DEFLATED) as z:
 for path in list(P.glob('*'))+[P.parent/'vectors'/name for name in ['corpus.npz','all.npz','sources.tsv','model.py']]:
  if path.is_file():z.write(path,path.relative_to(P.parent))
with zipfile.ZipFile(P.parent/'masked114.zip') as z:assert z.testzip() is None
