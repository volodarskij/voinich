import sys,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent))
from source import *
import ast
data=load('ZL_words.tsv')
imgs=[]
for d in data:
 if not (d['clean']=='1' and d['role']=='end' and float(d['slack'])>=3 and d['tail'] in 'mg') and not (d['role'] in ('end','line') and float(d['slack'])>=1.5 and d['tail']=='g'):continue
 f=fol(d['p'])
 x1,y1,x2,y2=ast.literal_eval(d['box'])
 left=max(0,x1-130); right=min(f['width'],round(float(d['margin'])+90))
 top=max(0,y1-65); bot=min(f['height'],y2+65)
 q=f'{left},{top},{right-left},{bot-top}'
 imgs.append(dict(loc=d['id'],word=d['word'],slack=round(float(d['slack']),1),role=d['role'],url=url(d['p'],q,'720,' if right-left>720 else 'full'),file='scans/'+d['id']+'.jpg'))
write('scans.tsv',imgs)
def readimage(d):
 if not Path(d['file']).is_file():
  r=subprocess.run(['curl','-fsSL','--max-time','30','--retry','1',d['url'],'-o',d['file']])
  if r.returncode:print(d['loc'],r.returncode,flush=True)
if __name__=='__main__':
 Path('scans').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(readimage,imgs))
