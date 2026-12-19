from pathlib import Path
import sys
S=Path(__file__).absolute().parent
sys.path.insert(0,str(S.parent/'width'))
from choose import *
import subprocess,concurrent.futures
def fetch(row):
 dst=S/(row['file']+'.jpg')
 if dst.exists() and dst.read_bytes().startswith(b'\xff\xd8'):return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',row['url'],'-o',str(dst)],check=True)
if __name__=='__main__':
 cards=[]
 for p in ['f107r','f107v','f99r','f99v','f89r2','f89v1','f41v','f47v','f8v','f84r','f68r1']:
  f=fol(p)
  cards.append(dict(file=p,url=f['service']+'/full/!1400,1400/0/default.jpg'))
 for r in rows:
  if (not r['gap'] and r['both'] and r['width']>=4) or r['id']=='f99v.10.w7':
   f=fol(r['page']);h=r['h'];x=max(0,round(r['x0']-7*h));y=max(0,round(r['y']-6*h));w=min(f['width']-x,round(r['x1']+7*h-x));v=min(f['height']-y,round(10*h))
   cards.append(dict(file=r['id'],url=f['service']+f'/{x},{y},{w},{v}/full/0/default.jpg'))
 write(S/'images.tsv',cards)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,cards))
