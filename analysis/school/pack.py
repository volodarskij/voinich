"""Bundle this study and local inputs, keeping paths relative to voinich/."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
from tempfile import TemporaryDirectory
import subprocess
import sys
import re
from urllib.parse import unquote
root=Path(__file__).resolve().parents[2]
files=['data/ZL3b-n.txt','analysis/stage61/out/manuscript.tsv','analysis/stage30/refs/explorer.zip',
       'analysis/stage30/refs/NOTICE.md','analysis/stage38/iv.py','analysis/stage38/measure.py','analysis/stage38/source.py',
       'analysis/stage38/ink/README.md','analysis/stage38/ink/all.npz','analysis/stage38/ink/all.tsv',
       'analysis/stage38/ink/extra.npz','analysis/stage38/ink/extra.tsv','analysis/author/README.md','analysis/author/tchedy.py',
       *['analysis/stage34/hand/cache/'+p+'.jpg' for p in ['f57r','f66v']],
       *['analysis/stage38/cache/'+p+'.jpg' for p in ['f115r','f113v']+['f'+str(s)+d for s in (41,43,46,48) for d in 'rv']]]
base=root/'analysis/school'
files.extend(str(p.relative_to(root)) for p in sorted(base.rglob('*')) if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts)
if (root/'Войнич_школа.md').exists():
    files.append('Войнич_школа.md')
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
dest=root/'Войнич_школа.zip'
with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
    for f in files:
        z.write(root/f,f)
    z.writestr('sha256.txt',''.join(digest(root/f)+'  '+f+'\n' for f in files))
print(dest,dest.stat().st_size,len(files),flush=True)
with TemporaryDirectory() as td:
    destdir=Path(td)
    with ZipFile(dest) as z:
        assert z.testzip() is None
        z.extractall(destdir)
    for f in files:
        path=destdir/f
        assert digest(root/f)==digest(path)
        if path.suffix=='.md' and 'stage38/ink/' not in f:
            for url in re.findall(r'\]\(([^)]+)\)',path.read_text()):
                if '://' not in url and not url.startswith('#'):
                    assert (path.parent/unquote(url.split('#')[0])).exists(),(path,url)
    print('Contents verified',flush=True)
    subprocess.run([sys.executable,'-B','analysis/school/reproduce.py']+sys.argv[1:],cwd=td,check=True)
    diff=[f for f in files if digest(destdir/f)!=digest(root/f)]
    print('Files that differ after reproduction:',diff)
    assert not diff
