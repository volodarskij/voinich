from pathlib import Path
from math import *
import sys,random,subprocess,concurrent.futures,shutil
S=Path(__file__).absolute().parent
sys.path.insert(0,str(S.parent/'width'))
from measure import write,load
# centres from Yale regions in this folder, chosen without computing angles
column=load(S.parent/'column/key.tsv')
xy={int(r['locus']):(int(r['x']),int(r['y'])) for r in column if r['kind']=='Q'}
slots={
 5:[(1266,665),(2551,1081),(2113,2285),(985,1971)],
 9:[(1570,530),(2655,1378),(1801,2380),(834,1690)],
 10:[(1652,539),(2641,1455),(1734,2371),(836,1619)],
 10.5:[(1690,538),(2642,1490),(1698,2370),(834,1582)],
 11:[(1788,536),(2645,1546),(1626,2379),(816,1511)]}
def angle(x,y):
 return degrees(atan2(x-1742,1452-y))%360
def getrow(key,x,y,w,h,ang=None):
 a=round(-angle(x,y))%360 if ang is None else ang
 return [key,f'https://collections.library.yale.edu/iiif/2/1006187/{x-w//2},{y-h//2},{w},{h}/full/{a}/default.jpg']
def generate():
 choices=[];cases=[]
 for r in column:
  if r['kind']=='C':choices.append([int(r['locus']),r['url']])
 for j in range(4):
  choices.append(getrow('v'+str(j),*slots[5][j],66,66))
  choices.append(getrow('z'+str(j),*xy[13+17*j],72,72))
  x,y=slots[10][j];a,b=slots[10.5][j]
  cases.append(getrow('AV'+str(j),(x+a)//2,(y+b)//2,108,108))
  x,y=xy[16+17*j];a,b=xy[17+17*j]
  cases.append(getrow('CB'+str(j),(x+a)//2,(y+b)//2,144,144))
  cases.append(getrow('X'+str(j),*xy[6+17*j],96,96))
  cases.append(getrow('T'+str(j),*slots[11][j],92,92))
 rr=random.Random(27412)
 rr.shuffle(choices);rr.shuffle(cases)
 rows=[dict(card=f'{tag}{i+1:02}',src=k,url=url) for tag,bunch in [('A',choices),('B',cases)] for i,(k,url) in enumerate(bunch)]
 write(S/'key.tsv',rows)
 return rows
def fetch(r):
 dest=S/'blind'/(r['card']+'.jpg')
 if dest.exists() and dest.read_bytes().startswith(b'\xff\xd8'):return
 match=next((x for x in column if x['url']==r['url']),None)
 if match:shutil.copyfile(S.parent/'column/blind'/(match['card']+'.jpg'),dest);return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',r['url'],'-o',str(dest)],check=True)
if __name__=='__main__':
 cards=generate();(S/'blind').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,cards))
