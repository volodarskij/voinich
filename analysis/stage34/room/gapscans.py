import sys,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent))
from source import *
import random
rows=[d for d in load('ZL_words.tsv') if d['role']=='cut' and float(d['gap'])>=1]
sample=[]
for d in rows:
 if d['tail'] not in 'mg':continue
 refs=[z for z in rows if z['p']==d['p'] and z['tail'] not in 'mg' and z not in sample]
 sample.extend([d]+sorted(refs,key=lambda z:abs(float(z['gap'])-float(d['gap'])))[:2])
random.Random(9014).shuffle(sample)
imgs=[]
for n,d in enumerate(sample):
 f=fol(d['p'])
 w=next(a for a in f['words'] if a[0]==d['id']+'.w'+str(d['index']))
 x1,y1,x2,y2=w[2]
 s=float(d['scale'])
 b=f['lines'][w[1]][4]
 y=b[0]+b[1]*x2 if not b[5] else b[8]+b[9]*(x2-b[6])/b[7]+b[10]*((x2-b[6])/b[7])**2
 top=round(y-s*.4)
 q=f'{x2},{top},{round(s)},{round(s*.6)}'
 imgs.append(dict(blind=n,id=d['id'],word=d['word'],tail=d['tail'],gap=d['gap'],url=url(d['p'],q,'full'),file='gaps/'+str(n)+'.jpg'))
write('gapscans.tsv',imgs)
def readimage(d):
 if not Path(d['file']).is_file():
  r=subprocess.run(['curl','-fsSL','--max-time','20','--retry','1',d['url'],'-o',d['file']])
  if r.returncode:print(d['blind'],r.returncode,flush=True)
if __name__=='__main__':
 Path('gaps').mkdir(exist_ok=True)
 print(len(imgs),flush=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(readimage,imgs))
