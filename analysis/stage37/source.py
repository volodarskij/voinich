from iv import *
from collections import Counter,defaultdict
import zipfile,json,csv,subprocess,concurrent.futures,math
from functools import lru_cache
zipv=zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip')
@lru_cache(120)
def fol(p):
 try:return json.loads(zipv.read('data/v1/folio/'+p+'.json'))
 except KeyError:return None
def write(dest,rows):
 with open(dest,'w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def load(dest):
 with open(dest) as f:return list(csv.DictReader(f,delimiter='\t'))
def get(d):
 name,link=d;file=B/(name+'.jpg')
 if file.exists() and file.read_bytes().startswith(b'\xff\xd8'):return
 file.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fsSL','--max-time','40','--retry','3',link,'-o',str(file)],check=True)
def fetch(pairs,d):
 write(B/d,[dict(file=k+'.jpg',url=v) for k,v in pairs])
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(get,pairs))
def url(p,q='full',w='full',r=0):
 return fol(p)['service']+f'/{q}/{w}/{r}/default.jpg'
