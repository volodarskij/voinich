from pathlib import Path
import numpy as np,sys,json,zipfile,csv
from collections import defaultdict
from multiprocessing import Pool
from PIL import Image
P=Path(__file__).resolve().parent
V=P.parent/'vectors'
sys.path.insert(0,str(V))
from model import net
a=dict(np.load(V/'corpus.npz'));test=a['test'];pages=a['pages'];C=a['C']
abc,y=np.unique(C[:,1],return_inverse=True)
def save(name,h,vals):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(vals)
def patch(A,x,y,l,r):
 b=A[y-40:y+20,x-160:x+160].copy()
 assert b.shape==(60,320)
 def encode(b):
  b[:,160-l:160+r]=255
  two=np.stack([b[:,112-l:160-l],b[:,160+r:208+r]])
  return (two<148).reshape(2,10,6,8,6).sum((2,4)).astype('uint8')
 z=encode(b)
 b[:,160-l:160+r]=0
 assert np.array_equal(z,encode(b))
 return z
def process(p):
 with zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip') as z:f=json.loads(z.read('data/v1/folio/'+p+'.json'))
 g=f['glyphs'];W=f['words'];L=f['lines']
 path=P.parent/'stage38/cache'/(p+'.jpg')
 if not path.exists():path=V/'scans'/(p+'.jpg')
 A=np.asarray(Image.open(path).getchannel('G'))
 D=defaultdict(list);byline=defaultdict(list);para=defaultdict(list)
 for i,(wi,c,b,t,*_) in enumerate(g):
  line=W[wi][1];byline[line].append(i)
  if line not in para[L[line][2]]:para[L[line][2]].append(line)
  if i and i+1<len(g) and all(j[3]=='T1' for j in g[i-1:i+2]):D[W[wi][0],*(j[1] for j in g[i-1:i+2])].append(i)
 R=None;out=[]
 for j in np.flatnonzero(pages==p):
  options=D[a['words'][j],*C[j]]
  if len(options)>1:
   if R is None:
    import extractor as s
    s.pages=[p];s.extend=path.parent.name=='scans';s.ink=lambda _:A<148
    R=s.extract()[0]
   _,_,h,x,w=R[a['I'][j]];x,w,h=map(int,(x,w,h))
   options=[i for i in options if x-2<=(g[i][2][0]+g[i][2][2])/2<x+w+2 and abs(g[i][2][3]-13-h)<20]
  assert len(options)==1
  i=options[0];wi,c,b=g[i][:3];line=W[wi][1];group=byline[line];q=group.index(i);ls=para[L[line][2]]
  left,_,right,bottom=b;x=(left+right)//2;h=bottom-13
  if L[line][4] and L[line][4][0] is not None:
   u,v=L[line][4][:2];h=round(u+v*x)-13
  h=max(40,min(len(A)-20,h))
  l=x-left;r=right-x;fixed=max(40,l+6,r+6)
  assert fixed<=112
  feats=[patch(A,x,h,m,n) for m,n in [(l,r),(l+6,r+6),(fixed,fixed)]]
  text=[]
  for dist in range(1,33):
   for t in (q-dist,q+dist):
    if t<0 or t>=len(group):text.append('#')
    else:
     a1=g[group[t]];text.append(a1[1] if a1[3]=='T1' and a1[1].isalpha() else '?')
  assert text[:2]==list(C[j,[0,2]])
  layout=[int(g[i-1][0]!=wi),int(g[i+1][0]!=wi),q/len(group),line/len(L),ls.index(line)/len(ls),int(line==ls[0]),int(line==ls[-1])]
  out.append((j,feats,text,layout,[i,x,h,l,r,fixed]))
 return out
if __name__=='__main__':
 with Pool(5) as pool:out=sorted(t for block in pool.imap_unordered(process,np.unique(pages)) for t in block)
 J,B,T,H,loc=zip(*out);assert list(J)==list(range(len(C)))
 signs,S=np.unique(np.array(T),return_inverse=True)
 np.savez_compressed(P/'masked.npz',B=B,S=S.reshape(-1,64),signs=signs,H=H,loc=loc)
 print(len(out),len(signs),np.max(np.array(loc)[:,-1]))
