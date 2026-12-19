"""Assemble the portable edition, validate every entry and verify a clean extraction."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,os,re,subprocess,sys,zipfile
from dossier import HERE,ROOT,NAME
from verify import check_edition

def digest(data):return hashlib.sha256(data).hexdigest()

def members():
    items={NAME+ext:(ROOT/(NAME+ext)).read_bytes() for ext in ('.md','.pdf','.html')}
    start=HERE/'СТАРТ.txt'
    if not start.is_file():start=ROOT/'СТАРТ.txt'
    items['СТАРТ.txt']=start.read_bytes()
    for f in HERE.iterdir():
        if f.is_file() and not f.is_symlink() and f.suffix in {'.py','.tsv','.md','.css','.cjs','.js','.html'}:
            assert re.fullmatch(r'[A-Za-z0-9_]+\.[a-z]+',f.name),f
            items['analysis/writing/'+f.name]=f.read_bytes()
    for file in ('analysis/writing/README.md',NAME+'.md'):
        for link in re.findall(r'\]\(([^)]+)\)',items[file].decode('utf-8')):
            if link.startswith(('https://','http://','#')):continue
            local=os.path.normpath(os.path.join(os.path.dirname(file),link)).replace(os.sep,'/')
            assert local in items,(file,local)
    items['SHA256SUMS.txt']=''.join(digest(items[k])+'  '+k+'\n' for k in sorted(items)).encode('utf-8')
    return items

def pack():
    check_edition()
    files=members()
    label='MS408/'
    with TemporaryDirectory(prefix='ms408-pack-',dir=ROOT) as folder:
        tmp=Path(folder)
        archive=tmp/(NAME+'.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
            for k in sorted(files):
                f=zipfile.ZipInfo(label+k,(2026,12,15,0,0,0))
                f.create_system=3
                f.external_attr=0o100644<<16
                z.writestr(f,files[k],compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
        with zipfile.ZipFile(archive,'r') as z:
            assert z.testzip() is None
            assert len(z.infolist())==len(files)
            for k,v in files.items():
                assert z.read(label+k)==v,k
            z.extractall(tmp)
        root=tmp/'MS408'
        scripts=root/'analysis'/'writing'
        def python(*args):
            subprocess.run([sys.executable,'-B',*map(str,args)],cwd=scripts,check=True)
        python('verify.py','--extract',tmp/'photo')
        python('build.py',tmp/'photo','--out',tmp/'rebuilt')
        for ext in ('.md','.html'):
            assert (tmp/'rebuilt'/(NAME+ext)).read_bytes()==files[NAME+ext]
        python('replay.py')
        final=ROOT/archive.name
        print(final,len(files),'entries',archive.stat().st_size,'bytes',digest(archive.read_bytes()))
        archive.replace(final)

if __name__=='__main__':pack()
