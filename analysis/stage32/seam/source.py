from pathlib import Path
import subprocess,concurrent.futures,sys
S=Path(__file__).absolute().parent
sys.path.insert(0,str(S.parent/'width'))
from measure import *
def sources():
 v=[]
 def add(k,j,s,scale='full',angle=0):
  v.append(dict(file=k,url=f'https://collections.library.yale.edu/iiif/2/{j}/{s}/{scale}/{angle}/default.jpg'))
 add('overview',1006187,'635,570,769,760')
 add('f67v1',1006195,'2500,100,2559,2920','1300,')
 add('f67r1',1006194,'765,534,1100,600')
 add('f57v.1',1006187,'705,516,249,199','full',47)
 add('f67r1.6.16',1006194,'1900,2330,400,385','full',227)
 add('f67r1.6.37',1006194,'376,980,425,390','full',59)
 add('f67v1.27',1006195,'2770,1745,650,650','full',222)
 add('f99v.11',1006247,'1280,538,929,476')
 for p in ['f66r.68','f86v6.36','f100v.15','f112r.10','f115v.39','f111r.52','f58v.4','f106r.23','f77v.26']:
  f=fol(p.split('.')[0]);ws=[w for w in f['words'] if w[0].startswith(p+'.w') and w[2] and w[3] in ['dair','dairal','dairol']]
  if not ws:continue
  x,y,t,u=ws[-1][2]
  x=max(x-198,0)
  add(p,f['service'].split('/')[-1],f'{x},{y-139},{min(f["width"]-x,750)},311')
 for s in ['2150,465,470,610','2180,1640,480,630','915,1820,760,680','665,815,470,690']:add('../column/'+s,1006187,s)
 add('../column/left',1006192,'218,150,282,2600')
 add('../column/ring',1006187,'full','!1850,1850')
 for s in ['1450,420,505,270','2500,1180,300,510','1440,2210,580,310','650,1150,335,580','1200,530,205,206','2450,963,253,301','1940,2210,312,236','765,1820,372,258','257,795,160,169']:add('../split/'+s,1006192 if s.startswith('257') else 1006187,s)
 for s in ['650,398,320,660','720,1150,210,680','700,1840,210,540']:add('../anchor/'+s,1006171,s)
 write(S/'urls.tsv',v)
 return v
def fetch(r):
 dest=S/(r['file']+'.jpg')
 if dest.exists() and dest.read_bytes().startswith(b'\xff\xd8'):return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',r['url'],'-o',str(dest)],check=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,sources()))
