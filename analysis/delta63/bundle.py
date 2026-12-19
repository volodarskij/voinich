"""Prepare the study with local inputs and test the extracted archive."""
from pathlib import Path
import zipfile,tempfile,hashlib,re,os,subprocess,sys
D=Path(__file__).resolve().parent;A=D.parent;ROOT=A.parent
PAGES=['f77r','f80r','f106r','f108r','f114v','f115r']
def external():
    files={ROOT/'data/ref/italian.txt',ROOT/'data/ZL3b-n.txt'}
    files.update(A/'stage38/cache'/f'{pg}.jpg' for pg in PAGES)
    files.update(A/'stage61/sources'/f for f in (A/'stage61/sources').glob('*.html'))
    files.update(A/'stage61'/p for p in ['corpus61.py','fetch.py','stream.py','wikilatin.py','out/sources.tsv'])
    files.update(A/p for p in ['stage30/refs/NOTICE.md','stage30/refs/explorer.zip','stage31/historical/articles.json','stage30/iv.py','stage27/IT2a-n.txt','stage31/german/README.md','stage31/german/articles.json','stage35/history/sources.tsv','stage35/history/rows.jsonl.gz','stage35/history/README.md'])
    files.update(A/'plain62'/p for p in ['bank.py','east.py','anagram.py','run.py','anyword.py','extend.py','paths.py','psalms.py','out/vulgate.tsv','binary/targets.tsv'])
    files.update(p for p in (A/'plain62/source').glob('*') if p.suffix in ('.html','.zip'))
    return files
def digest(name,items):
    assert all(f.is_file() for f in items)
    (D/name).write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+os.path.relpath(p,D)+'\n' for p in sorted(items)))
def listfiles():
    methods=set();results=set()
    for p in D.rglob('*'):
        if not p.is_file() or set(p.parts)&{'.parts','__pycache__'} or 'pilot11.' in p.name:continue
        rel=str(p.relative_to(D))
        if p.suffix in ('.py','.template','.js','.cpp','.sh','.md'):methods.add(p)
        elif p.suffix in ('.tsv','.stats','.raw','.html') and not p.name.startswith('initial.'):results.add(p)
        elif p.parent==D/'corpus' and p.suffix=='.txt':results.add(p)
        elif p.suffix=='.sha256' and p.name not in ('inputs.sha256','outputs.sha256'):methods.add(p)
    methods.update([D/'chant/data/latest.json',D/'chant/data/extract.tsv.gz'])
    return methods,results
def build(archive):
    methods,results=listfiles();inputs=external()|methods
    docs={ROOT/'ЭТАП_63_РАЗНОСТИ.md',A/'stage61/reader.html'}
    digest('inputs.sha256',inputs);digest('outputs.sha256',results)
    files=inputs|results|docs|{D/'inputs.sha256',D/'outputs.sha256'}
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(files):
            name=str(p.relative_to(ROOT))
            if p==A/'stage61/reader.html':
                src=re.sub(r'"local":"\.\./stage38/cache/(f\w+)\.jpg"',lambda m:m[0] if m[1] in PAGES else '"local":""',p.read_text())
                z.writestr(name,src)
            else:z.write(p,name)
    print(archive,len(files),archive.stat().st_size,flush=True)
def test(archive,mode='--fast'):
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as tmp:
        assert z.testzip() is None
        z.extractall(tmp)
        f=Path(tmp)/'analysis/delta63'
        subprocess.run([sys.executable,'-B','reproduce.py',mode],cwd=f,check=True)
if __name__=='__main__':
    dest=ROOT/'Войнич_63_разности.zip'
    build(dest)
    test(dest,'--full' if '--full' in sys.argv else '--fast')
