from pathlib import Path
import sys,random,concurrent.futures,subprocess,shutil
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from material import data
source={'f88r.16':(1300,1175,710,700),'f89v2.5':(2290,245,578,760),'f99r.2':(380,120,480,580),
'f99r.11':(1970,90,565,600),'f99v.7':(1890,81,348,530),'f99v.27':(952,1575,530,617),
'f99v.30':(1710,1550,590,644),'f100v.8':(1840,870,770,760),'f102v2.3':(485,430,330,480),
'f102r2.21':(5380,2360,1150,1200),'f102v1.17':(1000,1680,1010,1130)}
def mapping():
 r=random.Random(271)
 bags=[list(source),['f13r','f87v','f55v','f56r','f53v','f13v','f24v','f36r','f18v','f19r']]
 for k,bag in enumerate(bags):
  r.shuffle(bag)
  for j,t in enumerate(bag):
   p=t.split('.')[0];d=data(p)
   reg=','.join(map(str,source[t]))+'/!650,600' if k==0 else 'full/!770,860'
   yield (('A' if k==0 else 'B')+str(j+1).zfill(2),t,d['service']+'/'+reg+'/0/default.jpg')
def download(item):
 name,src,url=item;f=D/'trial'/(name+'.jpg')
 if not f.exists():
  subprocess.run(['curl','-fsSL','--retry','3','--max-time','90',url,'-o',str(f)],check=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(download,mapping()))
 with (D/'source.tsv').open('w') as f:
  print('id','locus','url',sep='\t',file=f)
  for t in mapping():print(*t,sep='\t',file=f)
