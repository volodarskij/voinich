"""Bundle the local reports, selected scans and inputs. Do not copy executables."""
from dependencies import *
from zipfile import ZipFile, ZIP_DEFLATED
import tempfile,sys,subprocess,re
pages={'f111r','f114v','f1r','f4r','f103r'}
files=set(dependencies())
files.update(D.parent/'stage38/cache'/(p+'.jpg') for p in pages)
files.update(D.parent/p for p in ['stage61/reader.html','stage61/out/manuscript.tsv','stage31/historical/README.md','stage33/first/f1r.jpg','stage33/refs/f4r.jpg','stage33/key/README.md'])
files.update(p for p in D.rglob('*') if p.is_file() and p.suffix and '__pycache__' not in p.parts)
def test(archive):
    with ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
        assert z.testzip() is None
        z.extractall(tmp)
        f=Path(tmp)/'analysis/plain62'
        subprocess.run([sys.executable,'-B','reproduce.py','--later' if '--later' in sys.argv else '--fast'],cwd=f,check=True)
        for name in ['f111r.html','f114v.html']:
            for link in re.findall('href="([^"]+)"',(f/name).read_text()):
                if link.startswith('https:'):continue
                assert (f/link.split('#')[0]).is_file(),link
        print(len(z.namelist()),'files',archive.stat().st_size,'bytes',flush=True)
def bundle(archive,docs):
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
        for p in sorted(files|docs):
            name=str(p.relative_to(PROJECT))
            if p==D.parent/'stage61/reader.html':
                src=p.read_text()
                src=re.sub(r'"local":"\.\./stage38/cache/(f\w+)\.jpg"',lambda m: m[0] if m[1] in pages else '"local":""',src)
                z.writestr(name,src)
            else:z.write(p,name)
    test(archive)
if __name__=='__main__':
    if '--later' in sys.argv:
        with tempfile.TemporaryDirectory() as t:bundle(Path(t)/'check.zip',set())
    else:bundle(PROJECT/'Войнич_62_на_виду.zip',{PROJECT/'ЭТАП_62_НА_ВИДУ.md'})
