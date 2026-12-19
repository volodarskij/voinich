"""Recalculate derived tables in a clean temporary directory; never overwrite the edition.
See README.md. All source data are local. Nothing is downloaded or run from an archive.
"""
import argparse, csv, hashlib, os, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from dossier import HERE,rows

def digest(p):
    with p.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def run(path,mode):
    use={'offline':set(),'text':{'text'},'full':None}[mode]
    for item in rows('source_files'):
        if use is not None and item['set'] not in use:continue
        p=path/item['filename']
        if not p.is_file():raise SystemExit('Missing required input '+str(p))
        if digest(p)!=item['sha256']:raise SystemExit('Changed source '+str(p))
    print('Inputs OK',mode,flush=True)
    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONHASHSEED':'0'}
    other=[]
    with TemporaryDirectory(prefix='ms408-replay-') as name:
        work=Path(name)
        for f in HERE.glob('*.py'):shutil.copyfile(f,work/f.name)
        shutil.copyfile(HERE/'narrative.md',work/'narrative.md')
        for f in HERE.glob('*.tsv'):shutil.copyfile(f,work/f.name)
        def script(program,*args):
            print(program,flush=True)
            cp=subprocess.run([sys.executable,'-B',program+'.py',*map(str,args)],
                   cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            if cp.returncode:print(cp.stdout[-1700:]);cp.check_returncode()
        script('elements')
        if mode=='full':
            for first in ('extract','archetype','carbon','thumbnails'):script(first,path)
        if mode!='offline':
            for job in ['layout','orders','order_ui','boundary','nesting','mates']:script(job,path)
        script('topcheck')
        if mode=='full':
            for job in ('micro','angles'):script(job,path,work/'scratch')
            for job in ('fields','extract','register','clips','marks','rare','letters','book','qmarks','margins','sights'):
                script(job,path)
        image_args=(path,) if mode=='full' else ()
        script('forms',*image_args)
        script('sensitivity')
        script('transfer',*image_args)
        script('contexts',*image_args)
        for out in sorted(work.glob('*.tsv')):
            src=HERE/out.name
            if not src.is_file() or out.read_bytes()!=src.read_bytes():
                other.append(out.name)
                if src.is_file():
                    a=src.read_text().splitlines();b=out.read_text().splitlines()
                    print(out.name,len(a),len(b),'first mismatch',next((i for i,(l,r) in enumerate(zip(a,b),1)if l!=r),None))
    if other:raise SystemExit('Differences against the edition: '+', '.join(other))
    print('All derived tables agree with this edition for',mode)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',nargs='?',choices=['offline','text','full'],default='offline')
    ap.add_argument('inputs',type=Path,nargs='?',default=Path('.'))
    opts=ap.parse_args()
    run(opts.inputs.resolve(),opts.mode)
