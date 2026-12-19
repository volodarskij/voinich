"""Measure dark samples in original Yale rasters. Never writes altered images."""
from acquire import *
from PIL import Image
import numpy as np
from collections import defaultdict
from functools import lru_cache

# target boxes given in Yale full resolution. Use a single version of the
# original detail JPEG in both members of each target comparison.
targets={
 'f116v':[(1,1,'r',1,'A1'),(1,1,'r',2,'A2'),(1,2,'sh',1,'A3'),(1,2,'y',1,'A4')],
 'f104r':[(28,4,'r',1,'B1'),(28,4,'r',2,'B2'),(28,5,'sh',1,'B3'),(28,5,'y',1,'B4')],
 'f66r':[(82,1,'t',1,'C1'),(82,2,'n',1,'C2'),(82,4,'k',1,'C3')],
 'f114v':[(21,6,'t',1,'D1'),(21,6,'n',1,'D2'),(21,5,'k',1,'D3'),(21,7,'k',1,'D4')]}
# Trim overlap of sh with e; supply missing n. C2 upper loop and last
# minim are faint; mode boxes deliberately broadens the box to the left.
edits={'B3':[1073,2012,1126,2066],'C2':[463,3177,492,3216]}
modes={'standard':.4,'light':.3,'dark':.5,'boxes':.4}
letters=['n','k','t','r','sh','y']
def q1(a,q):
 return np.partition(a,int((len(a)-1)*q))[int((len(a)-1)*q)]
def stats(v,level):
 white,black=np.percentile(v,[80,3])
 if white-black<20:return
 y,x=np.where(v < white-level*(white-black))
 if len(x)<20:return
 x0,x1=q1(x,.02),q1(x,.98)
 y0,y1=q1(y,.02),q1(y,.98)
 h,w=float(y1-y0+1),float(x1-x0+1)
 if min(w,h)<7:return
 a=x[y<=y0+.4*h]
 b=x[y>=y0+.6*h]
 if min(len(a),len(b))<4:return
 reach=(float(np.median(b))-q1(a,.1))/h
 ix=np.clip((x-x0)*4//int(w),0,3)
 iy=np.clip((y-y0)*4//int(h),0,3)
 grid=np.bincount(ix+4*iy,minlength=16)/len(x)
 return {'contrast':round(white-black,2),'npx':len(x),'h':h,'w':w,
         'aspect':round(h/w,5),'reach':round(reach,5),
         **{'z'+str(i):round(g,6) for i,g in enumerate(grid)}}
def evaluate(p,detail):
 f=fol(p)
 path=base/'cache'/(p+('-detail' if detail else '')+'.jpg')
 x0,y0=0,0
 if detail:x0,y0=map(int,dict(parts())[p].split('/')[-4].split(',')[:2])
 rgb=np.asarray(Image.open(path))
 if not detail:assert rgb.shape[:2]==(f['height'],f['width'])
 byword=defaultdict(int)
 for j,(i,ch,box,tier,conf,trust) in enumerate(f['glyphs']):
  if ch not in letters:continue
  byword[i,ch]+=1
  wd=f['words'][i]
  wid,li,_,word=wd[:4]
  ln,kind=f['lines'][li][:2]
  last=int(j+1==len(f['glyphs']) or f['glyphs'][j+1][0]!=i)
  key=(int(ln.split('.')[1]),int(wid.split('.w')[1]),ch,byword[i,ch])
  if detail:
   mark=next((it[-1] for it in targets[p] if it[:4]==key),None)
   if not mark:continue
  else:
   if not box or tier!='T1' or kind!='P':continue
   if p in targets and key[0]==targets[p][0][0]:continue
   if ch=='n' and (not last or not word.endswith('in')):continue
   if ch=='y' and not last:continue
   mark='local' if p in local else 'control'
  for mode,level in modes.items():
   if mode=='boxes' and not detail:continue
   bounds=(box or [456,3177,492,3216]) if mode=='boxes' else edits.get(mark,box)
   a,b,c,d=bounds
   assert 0<=b-y0<d-y0<=rgb.shape[0] and 0<=a-x0<c-x0<=rgb.shape[1]
   pix=rgb[b-y0:d-y0,a-x0:c-x0].astype(float)
   lum=.299*pix[:,:,0]+.587*pix[:,:,1]+.114*pix[:,:,2]
   t=stats(lum,level)
   if t is None:
    assert not detail,(mark,mode)
    continue
   yield dict(role=mark,page=p,bif=f['bifolio'],hand=f['hand'],word=wid,eva=word,ch=ch,num=byword[i,ch],final=last,tier=tier,mode=mode,box=','.join(map(str,bounds)),**t)
if __name__=='__main__':
 rows=[]
 for p in controls+local:
  rows.extend(evaluate(p,False))
  print(p,len(rows),flush=True)
 write(base/'measures.tsv',rows)
 trg=[r for p in targets for r in evaluate(p,True)]
 assert len(trg)==sum(map(len,targets.values()))*len(modes)
 write(base/'targets.tsv',trg)
