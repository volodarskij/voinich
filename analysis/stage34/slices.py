"""Lossless subsets of measured sensor channels; npz arrays for off-line analysis."""
from field import *
bands=[1,4,6,7,15]
rect={'17r':dict(top=(1120,935,3200,1270),body=(730,1490,2780,1900),aim=(3710,2030,4320,2400)),
'116v':dict(top=(2440,845,4520,1500),first=(2480,540,3830,835))}
def clip(M,box,r=0):
 x,y,X,Y=box
 return M[y-r:Y+r,x-r:X+r]
if __name__=='__main__':
 S.mkdir(exist_ok=True)
 records=[];layout=[]
 for p in rect:
  for b in bands:
   f=path(p,b); plane=np.asarray(Image.open(f))
   assert plane.dtype==np.uint16 and plane.shape==(6132,8176)
   pieces={}
   def record(turn,key,box,pad):
    v=clip(np.rot90(plane,turn),box,pad)
    pieces[key]=v
    layout.append(dict(file=f.name,part=key,ccw=turn*90,x=box[0]-pad,y=box[1]-pad,w=v.shape[1],h=v.shape[0],array_sha256=sha256(v.astype('<u2').tobytes()).hexdigest()))
   for turn in [1,3]:
    for j,box in enumerate(fields(p)):record(turn,'w%d%d'%(turn,j),box,70)
   for key,box in rect[p].items():record(turn_for(p),key,box,0)
   np.savez_compressed(S/(p+'_%03d.npz'%b),**pieces)
   records.append(dict(name=f.name,size=f.stat().st_size,sha256=sha256(f.read_bytes()).hexdigest()))
 for f in sorted((B/'ms').glob('*.jpg')):records.append(dict(name=f.name,size=f.stat().st_size,sha256=sha256(f.read_bytes()).hexdigest()))
 write(S/'extract.tsv',layout);write(S/'manifest.tsv',records)
