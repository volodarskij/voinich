from pathlib import Path
import sys,random,concurrent.futures,subprocess
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from material import data
source={'f88r.6':(1600,150,860,750),'f89r2.2':(5420,140,765,905),
'f99v.6':(1560,77,433,548),'f99v.18':(1360,884,540,540),'f100v.10':(560,1500,980,930),
'f102v2.14':(1680,788,535,405),'f102v2.27':(1045,1525,955,810),
'f89v2.6':(2560,225,970,1090),'f102r2.21':(5380,2360,1150,1200),'f102r2.22':(6500,2350,1480,1210),'f102v1.17':(1000,1680,1010,1130)}
def mapping():
 r=random.Random(542)
 bags=[list(source),['f94r','f44v','f40v','f93r','f39v','f48v','f18v','f23r','f19r','f36r']]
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
