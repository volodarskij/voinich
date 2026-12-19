"""Bundle all new experiments plus source texts and the three frozen readers."""
import hashlib,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[1]
a=here.parent
seq=a/'memory/sequence'
files={p for p in here.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.log','.tmp'] and not p.name.startswith('.')}
files.update([repo/'Войнич_генератор.md',repo/'Войнич_генератор.html',repo/'data/ZL3b-n.txt',
              a/'stage27/IT2a-n.txt',a/'stage30/iv.py',a/'stage30/refs/NOTICE.md',a/'ai33/scribe/prepare.py'])
for name in ['train.py','models.py','inputs.py','train_plan.md']:files.add(seq/name)
for ed in ['ZL','IT']:
    files.add(seq/ed/'contrasts.tsv')
    for prefix in ['lstm','mamba','rnn']:
        files.update((seq/ed/'weights').glob(prefix+'_*.pt'))
dest=repo/'Войнич_генератор.zip'
hashes=[]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for file in sorted(files):
        key=file.relative_to(repo).as_posix()
        raw=file.read_bytes()
        hashes.append(hashlib.sha256(raw).hexdigest()+'  '+key+'\n')
        z.writestr(key,raw)
    z.writestr('SHA256SUMS',''.join(hashes))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest,len(hashes),'files',dest.stat().st_size,'bytes')
