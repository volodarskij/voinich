"""Save original Yale JPEG files without reencoding."""
import hashlib,sys,concurrent.futures,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from source import fol,write,url,load
controls='f41r f41v f48r f48v f57r f66v f58r f103r f105r f106r f107r f108r'.split()
local='f66r f114v f104r'.split()
def parts():
 return [(Path(r['file']).stem, r['url']) for r in load(base/'parts.tsv')]
def acquire(item):
 p,uri=item
 path=base/'cache'/(p+'.jpg')
 if not path.exists():
  subprocess.run(['curl','-fsSL','--max-time','60','--retry','2',uri,'-o',str(path)],check=True)
 data=path.read_bytes()
 assert data.startswith(b'\xff\xd8')
 print(p,len(data),flush=True)
 return dict(file=path.name,url=uri,sha256=hashlib.sha256(data).hexdigest())
if __name__=='__main__':
 (base/'cache').mkdir(exist_ok=True)
 pairs=[(p,url(p)) for p in controls+local]+[(p+'-detail',u) for p,u in parts()]
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  write(base/'originals.tsv',list(pool.map(acquire,pairs)))
