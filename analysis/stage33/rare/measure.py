"""Coordinates are local to the original IIIF responses. Save numbers only."""
from zones import zones
from inventory import *
import numpy as np
from PIL import Image,ImageFilter
images=root/'iiif'
column=root/'../../stage32/column'
centers={
'f49v':[(270,95),(263,258),(267,324),(275,430),(267,508),(276,581),(274,657),(260,746),(262,828),(241,945),(235,1039),(237,1150),(222,1208),(205,1341),(218,1451),(199,1536),(189,1613),(179,1687),(179,1772),(172,1840),(175,1904),(152,1974),(146,2072),(130,2151),(146,2215),(138,2310)],
'f69r':[(158,182),(267,107),(369,131),(437,246),(324,373)],
'f75v':[(187,96),(191,162),(190,212),(208,257),(230,284),(226,343)],
'f76r':[(86,152),(94,269),(86,392),(76,555),(75,718),(84,887),(95,1083),(100,1234),(100,1481)]}
def read(name):return list(csv.DictReader(open(root/(name+'.tsv')),delimiter='\t'))
def norm(p):
 p=p.astype(np.float32)
 p-=p.mean(axis=0)
 return p/np.sqrt((p**2).sum()/len(p))
def ink(img,x,y):
 # Native-pixel radius and threshold grid as in shapes.py, with fewer settings.
 roi=img[max(0,y-32):y+33,max(0,x-32):x+33]
 i,j=np.indices(roi.shape);dist=(i-min(y,32))**2+(j-min(x,32))**2
 mask=dist<31**2
 lo,bg=np.percentile(roi[mask],[1,50])
 out=[]
 for t in [.35,.5,.65]:
  p=np.argwhere(mask&(roi<bg-(bg-lo)*t))
  if len(p)<5:return None
  out.append(norm(p))
 return out
def chamfer(a,b):
 if a is None or b is None:return 1.
 def dist(z,w):
  xx=z[:,0,None]-w[:,0];yy=z[:,1,None]-w[:,1]
  mat=xx*xx+yy*yy
  return (np.sqrt(mat.min(axis=0)).mean()+np.sqrt(mat.min(axis=1)).mean())/2
 return float(np.median([dist(z,w) for z,w in zip(a,b)]))
def get(path):
 with Image.open(path) as im:return np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.3)),dtype=float)
def run():
 rows=[]
 a=ink(get(column/'blind/C15.jpg'),42,42)
 b=ink(get(column/'blind/C28.jpg'),42,42)
 def add(group,key,txt,im,x,y,url):
  m=ink(im,x,y)
  rows.append([group,key,txt,round(chamfer(a,m),5),round(chamfer(b,m),5),x,y,url])
 for t in csv.DictReader(open(column/'key.tsv'),delimiter='\t'):
  idx=int(t['locus'])
  if t['kind']=='C':group='ref' if idx==38 else 'negative';key='f66r.'+str(idx)
  else:group='positive' if idx%17==0 else 'ring_other';key='f57v.3.'+str(idx)
  img=get(column/('blind/'+t['card']+'.jpg'));h,w=img.shape
  add(group,key,t['card'],img,w//2,h//2,t['url'])
 urls={r['id']:r['url']for r in read('zones')}
 zl=read_ivtff(sources['ZL'])
 for p,coords in centers.items():
  matches=[(l,w[0]) for l,k,w in zl if l.split('.')[0]==p and len(w)==1 and is_one(w[0])]
  assert len(matches)==len(coords)
  img=get(images/(p+'full.jpg'))
  for (l,w),(x,y) in zip(matches,coords):
   add('single',l,w,img,x,y,urls[p+'full'])
 for t in read('targets'):
  file=images/(t['id']+'.jpg')
  if t['selected']=='1' and file.exists():
   x,y=map(int,t['center'].split(','))
   add('word',t['id'],t['ZL'],get(file),x,y,t['url'])
 rows.sort(key=lambda t:t[3])
 save('scores.tsv',rows,'group id reference dist38 dist37 x y url')
 for gp in [['negative','positive','ref','ring_other'],['single'],['word']]:
  subset=[r for r in rows if r[0]in gp]
  print(gp,len(subset),[r[1:4]for r in subset[:12]])
 print('controls',[(r[1],r[3])for r in rows if r[0]=='positive' or r[1] in ('f66r.42','f66r.44')])
 print('37 single',sorted([(r[4],r[1]) for r in rows if r[0]=='single'])[:6])
if __name__=='__main__':run()
