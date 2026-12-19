"""Package the edition, calculations and unmodified source files; omit temporary caches."""
from core import B,ROOT,read
from pathlib import Path
import hashlib,sys,zipfile,shutil,os

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dependencies():
    common=['data/ZL3b-n.txt','data/voyn_101.txt',
        'analysis/stage27/IT2a-n.txt','analysis/stage30/refs/explorer.zip','analysis/stage30/refs/NOTICE.md',
        'analysis/stage61/out/manuscript.tsv','analysis/stage61/out/sources.tsv','analysis/stage61/wikilatin.py',
        'analysis/plain62/out/vulgate.tsv','analysis/stage34/originals.tsv','analysis/stage34/samples/extract.tsv',
        'analysis/stage34/samples/manifest.tsv','analysis/editor5/output/msi_registration.tsv',
        'analysis/editor5/output/msi_hash.tsv','analysis/editor5/input/f1r_msi.tsv',
        'analysis/stage32/radial/split.csv','analysis/stage32/column/key.tsv','analysis/writing/qmarks.tsv']
    for s in common:yield ROOT/s
    for z in read(B.parent/'stage61/out/sources.tsv'):yield ROOT/z['file']
    scans=[(B/s['path']).resolve() for s in read('images.tsv')]
    assert len(set(scans))==204
    yield from scans
    yield from (B.parent/'stage34/samples').glob('116v_*.npz')
    yield from (B.parent/'stage34/ms').glob('Voynich_116v*.jpg')
def local(source=False):
    for p in B.iterdir():
        if p.is_file():
            if p.name in ('inputs.sha256','results.sha256','strokes.npz','plain_test.npz') or p.name.startswith('.'):continue
            if source and p.suffix not in ('.md','.py','.cpp','.css','.js','.template','.sha256') and p.name not in ('sensor_values.npz','oldfrench.tsv','latin_refs.tsv.gz'):continue
            yield p
        elif p.name in ('study','anchors','find','spot','rim','near','tall'):
            for q in p.glob('*'):
                if q.name=='private.npz':continue
                if q.is_file() and (not source or q.name=='pilot.txt' or q.suffix in ('.md','.py','.cpp','.css','.js','.template','.sha256','.csv')):yield q
            yield from (p/'plates').glob('*')
        elif p.name in ('inputs','audit_format','audit_bad_rotation','challenge','challenge2','challenge3'):
            for q in p.glob('*'):
                if q.is_file() and (not source or not p.name.startswith('challenge') or q.name=='seed.txt'):yield q
            if p.name=='inputs':
                for d in ['RIT','BSB']:yield from (p/d).glob('*')
def manifest(name,paths,base):
    (B/name).write_text(''.join(f'{sha(p)}  {p.relative_to(base).as_posix()}\n' for p in sorted(set(paths))))
def sources(dest):
    if dest.exists():raise FileExistsError(dest)
    for p in set(dependencies())|set(local(True)):
        assert p.is_file()
        f=dest/p.relative_to(ROOT);f.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,f)
    print('Offline input tree',dest)
def package():
    refs=set(dependencies())
    files=set(local())
    manifests={B/'results.sha256',B/'inputs.sha256'}
    top={ROOT/'Войнич_чтение.pdf',ROOT/'Войнич_чтение.md',ROOT/'Два_ключа.html',ROOT/'Кольцо_57.html',ROOT/'Семь_подписей.html'}
    for p in refs|files|top:
        assert p.is_file() and p.resolve().is_relative_to(ROOT),p
    manifest('inputs.sha256',refs|top,ROOT)
    manifest('results.sha256',files,B)
    path=ROOT/'Войнич_чтение.zip'
    with zipfile.ZipFile(path.with_suffix('.partial'),'w',allowZip64=True) as z:
        for p in sorted(files|manifests|refs|top):
            name='Voynich_MS408/'+p.relative_to(ROOT).as_posix()
            kind=zipfile.ZIP_STORED if p.suffix in ('.jpg','.zip','.npz','.gz','.pdf') else zipfile.ZIP_DEFLATED
            info=zipfile.ZipInfo(name,date_time=(2026,12,16,0,0,0))
            info.external_attr=0o100644<<16
            z.writestr(info,p.read_bytes(),compress_type=kind,compresslevel=7)
    with zipfile.ZipFile(path.with_suffix('.partial')) as z:
        assert len(z.namelist())==len(files|manifests|refs|top) and z.testzip() is None
        print(len(z.namelist()),'files')
    path.with_suffix('.partial').replace(path)
    print(path,path.stat().st_size,sha(path))
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--sources':sources(Path(sys.argv[2]))
    elif len(sys.argv)==1:package()
    else:raise SystemExit('usage: bundle.py [--sources new_folder]')
