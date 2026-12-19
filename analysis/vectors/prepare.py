from pathlib import Path
import numpy as np,sys,json,zipfile
from collections import defaultdict
from multiprocessing import Pool
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'optical5'))
import extractor as scan
focus=scan.pages.copy()
def process(path):
 p=path.stem;out=P/'cache'/(p+'.npz')
 if out.exists() and (path.stat().st_size==0 or not __import__('os').getenv('REBUILD_WIDE')):return
 with zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip') as z:f=json.loads(z.read('data/v1/folio/'+p+'.json'))
 boxes=[]
 for j,(wi,c,b,t,*_) in enumerate(f['glyphs']):
  if not b or t!='T1' or not c.isalpha():continue
  x,y,u,v=b;boxes.append((j,(x+u)/2,v-13,x,u,c,f['words'][wi][0]))
 scan.pages=[p]
 scan.extend=path.parent.name=='scans'
 from PIL import Image
 assert Image.open(path).size==(f['width'],f['height'])
 scan.ink=lambda name:np.array(Image.open(path))[:,:,1]<148
 R,X,_=scan.extract()
 B=np.array([b[:5] for b in boxes]);match={};rev=defaultdict(list)
 if len(B):
  for i,r in enumerate(R):
   y,x,w=map(int,r[2:])
   idx=np.where((abs(B[:,2]-y)<20)&(B[:,1]>=x-2)&(B[:,1]<x+w+2))[0]
   if len(idx)!=1:continue
   j,_,_,l,h,c,word=boxes[idx[0]]
   if (min(x+w,h)-max(x,l))<.45*max(w,h-l):continue
   match[i]=(j,c,word);rev[j].append(i)
 M={i:m for i,m in match.items() if len(rev[m[0]])==1}
 ids=[]
 for i in range(1,len(R)-1):
  if not np.all(R[i-1,:3]==R[i+1,:3]) or not all(j in M for j in (i-1,i,i+1)):continue
  if all(M[j][0]==M[j-1][0]+1 and M[j][2].split('.w')[0]==M[i][2].split('.w')[0] for j in (i,i+1)):ids.append(i)
 I=sorted(M);lookup={v:k for k,v in enumerate(I)}
 np.savez_compressed(out,X=X[I],C=np.array([M[i][1] for i in I],str),word=np.array([M[i][2] for i in I],str),ids=np.array([lookup[i] for i in ids],int),raw=np.array(I,int),n=len(R),section=str(f['section']))
 print(p,len(R),len(ids),flush=True)
if __name__=='__main__':
 files=sorted((P.parent/'stage38/cache').glob('*.jpg'),key=lambda a:(a.stem not in focus,a.stem))
 with Pool(6) as pool:list(pool.imap_unordered(process,files))
