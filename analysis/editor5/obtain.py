"""Optional acquisition of exact IIIF regions or source data. Original files only."""
from catalog import *
import subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
def one(ab):
    filename,ref,w,h,sha0=ab
    def check(file):
        try:
            if not file.exists():return False
            if sha0 and sha(file)!=sha0:return False
            with Image.open(file) as im:
                if w and im.size!=(int(w),int(h)):return False
                im.verify()
            return True
        except (OSError,SyntaxError):return False
    if check(filename):return filename.name,'ok'
    filename.parent.mkdir(parents=True,exist_ok=True)
    assert ref.startswith(('https://collections.library.yale.edu/iiif/2/','https://www.voynich.nu/img/clips/'))
    tmp=filename.with_suffix('.partial')
    for i in range(3):
        q=subprocess.run(['curl','-fsSL','--max-time','90','--connect-timeout','15','--output',str(tmp),ref],capture_output=True)
        if q.returncode==0 and check(tmp):
            tmp.replace(filename);return filename.name,'ok'
        time.sleep(1+i)
    return filename.name,'error '+q.stderr.decode()[-150:]
def requests(mode):
    if mode=='atlas':
        return [(MEDIA/(a['id']+'.jpg'),a['url'],a['width'],a['height'],None) for a in read(OUT/'regions.tsv')]
    if mode=='yale':
        return list(dict.fromkeys([(SCAN/(a['sid']+'.jpg'),a['url'],a['width'],a['height'],a['sha256']) for a in read(OUT/'coverage.tsv')]))
    if mode=='clips':
        return [(IN/a['clip'].split('/')[-1],a['clip'],None,None,a['sha']) for a in read(OUT/'located.tsv')]
    raise ValueError('atlas / yale / clips')
def get(mode='atlas'):
    allr=requests(mode)
    failures=[]
    with ThreadPoolExecutor(max_workers=4 if mode=='atlas' else 2) as pool:
        for i,(name,status) in enumerate(pool.map(one,allr),1):
            if status!='ok':failures.append(name);print(name,status,flush=True)
            if i%20==0:print(i,len(allr),flush=True)
    if failures:raise ValueError(failures)
    if mode=='atlas':
        write(OUT/'images.tsv',[dict(id=name.stem,size=name.stat().st_size,sha256=sha(name),url=url)for name,url,_,_,_ in allr])
if __name__=='__main__':get(sys.argv[1] if len(sys.argv)>1 else 'atlas')
