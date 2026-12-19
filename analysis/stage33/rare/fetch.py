from inventory import *
import concurrent.futures,subprocess
from PIL import Image
imgdir=root/'iiif'
imgdir.mkdir(exist_ok=True)
def fetch_one(row):
 name,url=row
 dest=imgdir/(name+'.jpg')
 if not dest.exists():
  r=subprocess.run(['curl','-sfSL','--retry','1','--max-time','15',url,'-o',str(dest)])
  if r.returncode:return [name,url,'ERROR',r.returncode,'']
 try:
  with Image.open(dest) as im:im.verify()
 except Exception:return [name,url,'ERROR','BAD_JPEG','']
 return [name,url,'OK',dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest()]
def retrieve(name,urls):
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  rows=list(pool.map(fetch_one,urls))
 save(name+'.tsv',rows,'id url status bytes sha256')
 print(name,collections.Counter(r[2]for r in rows),sum(r[3] for r in rows if r[2]=='OK'))
if __name__=='__main__':
 retrieve('previews',[(p['folio'],p['service']+'/full/1000,/0/default.jpg') for p in each() if p['folio'] in ['f49v','f69r','f75v','f76r']])
