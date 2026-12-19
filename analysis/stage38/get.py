from source import *
from PIL import Image
import hashlib
def main():
 pages=sorted({r.p for r in read() if r.kind.startswith('P')and r.q in'ABCDEFGMT'},key=lambda p:(int(p[1:-1]),p[-1]))
 pages.sort(key=lambda p:0 if fol(p)['quire']=='M'else 1)
 rows=[]
 (B/'cache').mkdir(exist_ok=True)
 for p in pages:
  f=fol(p);rows.append(dict(p=p,q=f['quire'],sheet=f['bifolio'],url=url(p),width=f['width'],height=f['height']))
 def check(r):
  p=r['p']
  path=B/'cache'/(p+'.jpg')
  get(('cache/'+p,r['url']))
  with Image.open(path)as im:
   assert im.size==(r['width'],r['height'])
   im.verify()
  return dict(**r,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 with concurrent.futures.ThreadPoolExecutor(4)as pool:result=list(pool.map(check,rows))
 write(B/'originals.tsv',result)
if __name__=='__main__':main()
