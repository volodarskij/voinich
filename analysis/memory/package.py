"""Bundle the memory experiment, two offline readers and the historical data used here."""
from pathlib import Path
import hashlib,zipfile
here=Path(__file__).resolve().parent
root=here.parents[1]
sources=[here,root/'Войнич_память.md',root/'Войнич_память.html']
analysis=here.parent
for file in ['stage30/iv.py','stage30/refs/NOTICE.md','stage30/refs/explorer.zip','stage27/IT2a-n.txt',
             'herbal_features.json','aggregate_anchor.py','stage31/visual','ai33/README.md','ai33/protocol.md']:
    sources.append(analysis/file)
sources.extend([root/'data/ZL3b-n.txt',root/'Войнич_модели_ИИ.md'])
model=analysis/'ai33/scribe'
for pattern in ['*.py','*.md']:
    sources+=list(model.glob(pattern))
for ed in ['ZL','IT']:
    for basename in ['input.npz','positions.tsv','base.npz','SPAM.npz','SPAM_page.npz','metrics.tsv','answers.tsv']:
        sources.append(model/ed/basename)
inputs=set()
for src in sources:
    assert src.exists(),src
    for p in (src.rglob('*') if src.is_dir() else [src]):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.log','.pyc') or p.name.startswith('.'):continue
        inputs.add(p.relative_to(root))
z=root/'Войнич_память.zip'
digest=[]
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as f:
    for name in sorted(inputs):
        raw=(root/name).read_bytes()
        digest.append(f'{hashlib.sha256(raw).hexdigest()}  {name.as_posix()}\n')
        f.writestr(name.as_posix(),raw)
    f.writestr('SHA256SUMS',''.join(digest))
with zipfile.ZipFile(z) as f:assert f.testzip() is None
print(z,len(inputs),'inputs',z.stat().st_size,'bytes')
