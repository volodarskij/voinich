"""Small reproducibility bundle with selected local Yale scans and no binaries."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,re,tempfile,subprocess,sys
D=Path(__file__).resolve().parent
PROJECT=D.parents[1]
output=PROJECT/'Войнич_этап_61.zip'
pages={'f1r','f1v','f103v','f105v','f113r'}
extra=[PROJECT/n for n in ('ЭТАП_61.md','ФИНАЛ_чтение_f1r_RU.md','analysis/open56/README.md','analysis/stage31/historical/README.md')]
extra.extend(D/line.split('  ',1)[1] for line in (D/'inputs.sha256').read_text().splitlines() if '  ../' in line)
extra.extend(PROJECT/'analysis/stage38/cache'/(p+'.jpg') for p in pages)
files={p.resolve() for p in extra}
files.update(p for p in D.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix)
with ZipFile(output,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
    for p in sorted(files):
        name=str(p.relative_to(PROJECT))
        if p==D/'reader.html':
            # Avoid references to absent image files.
            src=p.read_text()
            src=re.sub(r'"local":"\.\./stage38/cache/(f\w+)\.jpg"',lambda m: m[0] if m[1] in pages else '"local":""',src)
            z.writestr(name,src)
        else:z.write(p,name)
with ZipFile(output) as z, tempfile.TemporaryDirectory() as tmp:
    assert z.testzip() is None
    z.extractall(tmp)
    html=Path(tmp)/'analysis/stage61/reader.html'
    old=html.read_bytes()
    subprocess.run([sys.executable,'-B','analysis/stage61/reproduce.py','--fast'],cwd=tmp,check=True)
    assert old==html.read_bytes()
    print(len(z.namelist()),'files',output.stat().st_size,'bytes')
