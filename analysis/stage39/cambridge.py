from source import *
import hashlib,gzip,xml.etree.ElementTree as ET
R=B/'refs'
def loadtei(id):
 return gzip.decompress((R/'cambridge'/(id+'.xml.gz')).read_bytes())
def gettei(id):
 link='https://services.cudl.lib.cam.ac.uk/v1/metadata/tei/'+id+'/'
 path=R/'cambridge'/(id+'.xml.gz')
 if path.exists():raw=loadtei(id)
 else:
  from subprocess import run
  x=run(['curl','-fsSL','--retry','2','--max-time','50',link],capture_output=True)
  if x.returncode:return dict(id=id,url=link,status=x.returncode,size=0,sha256='',lines=0,title='',rights='')
  raw=x.stdout
  ET.fromstring(raw);path.write_bytes(gzip.compress(raw,mtime=0))
 tree=ET.fromstring(raw)
 title=tree.find('.//{*}titleStmt/{*}title')
 body=tree.find('.//{*}body')
 return dict(id=id,url=link,status=0,size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),lines=len(body.findall('.//{*}lb'))if body is not None else 0,title=' '.join(''.join(title.itertext()).split())if title is not None else '',rights=' '.join(t.get('target','')for t in tree.findall('.//{*}licence')))
def download():
 (R/'cambridge').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(2)as pool:rows=list(pool.map(gettei,(R/'cambridge.txt').read_text().split()))
 write(R/'cambridge.tsv',rows)
if __name__=='__main__':download()
