from pathlib import Path
import math,sys,random,subprocess,concurrent.futures
S=Path(__file__).absolute().parent
sys.path.insert(0,str(S.parent/'width'))
from measure import write
# Column position, native pixels relative to (218,150)
left=[(58,226),(64,281),(73,340),(81,402),(68,482),(74,527),(85,594),(86,636),(92,717),(94,767),(108,843),(82,917),(91,980),(84,1083),(84,1152),(87,1226),(94,1300),(94,1383),(107,1457),(104,1527),(108,1581),(124,1653),(127,1727),(130,1792),(132,1864),(132,1925),(138,1976),(143,2029),(139,2083),(138,2166),(136,2236),(139,2291),(131,2352),(127,2428)]
# Centroids estimated directly on Yale preview. @172; original centers in anchor.
ring={1:[(500,433),(1176,413),(1159,1039),(555,1056)],
3:[(551,370),(1226,467),(1099,1091),(519,1027)],
6:[(662,304),(1272,572),(1000,1140),(465,947)],
13:[(975,290),(1272,841),(731,1146),(408,650)],
16:[(1107,352),(1208,981),(616,1099),(439,528)],
17:[(2332,782),(2412,2077),(1179,2202),(925,1006)]}
def crop(tag,key,x,y,rotation=0):
 url=f'https://collections.library.yale.edu/iiif/2/{1006192 if tag=="C" else 1006187}/{x-42},{y-42},84,84/full/{rotation}/default.jpg'
 return dict(kind=tag,locus=key,x=x,y=y,angle=rotation,url=url)
def prepare():
 rng=random.Random(301243);m=[]
 for i,(x,y) in enumerate(left):m.append(crop('C',16+i,x+218,y+150))
 rng.shuffle(m)
 for i,a in enumerate(m):a['card']=f'C{i+1:02}'
 groups=list(ring);rng.shuffle(groups)
 for i,n in enumerate(groups,1):
  for j,(x,y) in enumerate(ring[n]):
   if n!=17:x,y=round(x*3769/1850),round(y*3769/1850)
   rot=(-round(math.degrees(math.atan2(x-1742,1452-y))))%360
   a=crop('Q',n+17*j,x,y,rot);a['card']=f'Q{i}_{j+1}';m.append(a)
 write(S/'key.tsv',m);return m
def fetch(r):
 dest=S/'blind'/(r['card']+'.jpg')
 if dest.exists() and dest.read_bytes().startswith(b'\xff\xd8'):return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',r['url'],'-o',str(dest)],check=True)
if __name__=='__main__':
 cards=prepare();(S/'blind').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,cards))
