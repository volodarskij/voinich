"""Масштаб, нормированная форма, совпадение сторон одного листа."""
from inspect_mark import B,read,corr,smooth,np
import csv,itertools
from functools import lru_cache

def save(file,lines):
 with (B/file).open('w', newline='') as h:
  w=csv.writer(h,delimiter='\t',lineterminator='\n')
  for row in lines:w.writerow([round(x,4) if isinstance(x,(float,np.floating)) else x for x in row])
def rows(file):
 with (B/file).open() as h:return list(csv.reader(h,delimiter='\t'))[1:]

def sides():
 T=read('target')
 R=read('back')
 halves=[('sigma','half_v','implied_center_x11r','implied_center_y11r','best_r')]
 res=[('sigma','mirror','x11r','y11r','best_r','best_dist_gt_75','I50_I05_v','I50_I05_r')]
 for r in [1,2,3]:
  a=smooth(T,r)[160:218,179:251]
  b=smooth(R,r)
  for offset in (0,36):
   half=a[:,::-1][:,offset:offset+36]
   C=corr(b[30:360,285:520],half)
   y,x=np.unravel_index(C.argmax(),C.shape)
   halves.append([r,'R' if offset==0 else 'L',1930+285+x-offset+36,2150+30+y+29,C.max()])
  for mir in (True,False):
   C=corr(b[30:360,285:520],a[:,::-1] if mir else a)
   y,x=np.unravel_index(C.argmax(),C.shape)
   u,v=np.indices(C.shape)
   m=(u-y)**2+(v-x)**2>75**2
   p,q=x+285,y+30
   c=b[q:q+58,p:p+72]
   diff=lambda t:np.median(t)-np.percentile(t,5)
   res.append([r,mir,p+36+1930,q+29+2150,C.max(),C[m].max(),diff(a),diff(c)])
 save('mirror.tsv',res)
 save('halves.tsv',halves)

@lru_cache(None)
def gray(f):return read(f)
def feature(row,sigma,n=24,m=36):
 key,g,f,*box=row
 x,y,X,Y=map(int,box)
 img=gray(f)[y:Y,x:X]
 # Двулинейная интерполяция для вычисления коэффициента корреляции.
 def resample(arr,n):
  return np.stack([np.interp(np.linspace(0,len(row)-1,n),np.arange(len(row)),row) for row in arr])
 z=resample(resample(img,n).T,m).T
 z=smooth(np.pad(z,10,mode='edge'),sigma)[10:-10,10:-10]
 z=z.mean()-z
 return z/np.linalg.norm(z)
def score(boxes,sg):
 Z=np.array([feature(r,sg).ravel() for r in boxes])
 rr=Z@Z.T
 G=np.array([r[1] for r in boxes])
 labels=[r[0] for r in boxes]
 out=[]
 for i,(name,g,f,*dims) in enumerate(boxes):
  x,y,X,Y=map(int,dims)
  # исключение своего знака и его пары на f88r
  m=np.arange(len(boxes))!=i
  if name.startswith('88'):m&=~np.array([k.startswith('88') for k in labels])
  v=[np.mean(rr[i,m&(G==c)]) for c in ('8','d')]
  out.append([sg,name,g,X-x,Y-y,*v,v[1]-v[0],'d' if v[1]>v[0] else '8'])
 return out
def shapes():
 boxes=rows('boxes.tsv')
 res=[['sigma','id','group','w','h','mean_r_8','mean_r_d','diff_d_8','closer']]
 for sg in (1,1.5,2):
  r=score(boxes,sg)
  for c in ('8','d'):
   subset=[t for t in r if t[2]==c]
   print(sg,c,'width/height quantiles',np.percentile(np.array([t[3:5] for t in subset]),[0,50,100],axis=0).tolist(),'correct',sum(t[-1]==c for t in subset),'/',len(subset))
  for row in r[-2:]:print(row[1], 'mean r (8, d)', '%.4f %.4f'%tuple(row[5:7]))
  res.extend(r)
 save('shapes.tsv',res)
 alt=[res[0]+['split','top_L','top_R']]
 for split in (213,216,219):
  for tl in (174,177,180):
   for tr in (162,165,168):
    b=[r[:] for r in boxes]
    b[-2][4:6]=tl,split
    b[-1][3:5]=split,tr
    for t in score(b,1.5)[-2:]:alt.append(t+[split,tl,tr])
 save('sensitivity.tsv',alt)
 print('d hits / 27',[(letter,sum(t[-4]=='d' for t in alt[1:] if t[1]==letter)) for letter in ('L','R')])
 templates=np.array([feature(t,1.5).ravel() for t in boxes[:-2]])
 sensitivity=[['id','dx0','dy0','dx1','dy1','diff_d_8','diff_excluding_near_dd','diff_excluding_f88','r_same_88','r_same_dd']]
 for i,row in enumerate(boxes[-2:]):
  for dx in itertools.product((-3,0,3),repeat=4):
   b=row[:3]+[int(u)+d for u,d in zip(row[3:],dx)]
   f=feature(b,1.5)
   rs=templates@f.ravel()
   def mean(c,exc=()):
    return np.mean([r for r,t in zip(rs,boxes[:-2]) if t[1]==c and t[0] not in exc])
   specific=[rs[[t[0] for t in boxes].index(name)] for name in [('88a','88b')[i],('144','145')[i]]]
   sensitivity.append([row[0],*dx,mean('d')-mean('8'),mean('d',('144','145'))-mean('8'),mean('d')-mean('8',('88a','88b')),*specific])
 save('boundaries.tsv',sensitivity)
 for name in ['L','R']:
  a=np.array([row[5:] for row in sensitivity[1:] if row[0]==name])
  print(name,'d closer in 81 boxes (all, omit 144-145, omit 88, individual paired examples)',(a[:,:3]>0).sum(axis=0),sum(a[:,4]>a[:,3]))
if __name__=='__main__':
 for path,url in rows('urls.tsv'):
  data=(B/path).read_bytes()
  assert data[:2]==b'\xff\xd8'
 sides()
 shapes()
