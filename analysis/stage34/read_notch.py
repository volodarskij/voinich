"""One round sign immediately before r. The reported class is conditional on a/o."""
from notch import scores,rawdata
from PIL import Image
import argparse,numpy as np
def display(k,V):
 z,*s=scores(V)
 print(k,'a' if z>=.06 else 'o',f'{z:.5f}',*['%.5f'%x for x in s])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('images',nargs='*')
 p.add_argument('--xy',type=int,nargs=2,metavar=('X','Y'),help='center in an unrotated full-resolution Yale image')
 p.add_argument('--f116v',action='store_true',help='use five RIT channels for both circles, 60-pixel windows')
 a=p.parse_args()
 if not a.images and not a.f116v:p.error('Supply a 48x48 square or --f116v')
 print('image class score r35 r45 r55 r65 r75')
 if a.f116v:
  for _,_,k,_,v in rawdata():display(k,v)
 for name in a.images:
  im=Image.open(name)
  if im.getexif().get(274,1)!=1:p.error('Use an unrotated image')
  v=np.asarray(im.convert('L'),dtype=float)
  if a.xy:
   x,y=a.xy
   if x<24 or y<24:p.error('Center too near edge')
   v=v[y-24:y+24,x-24:x+24]
  if v.shape!=(48,48):p.error('Expected 48x48 without --xy, or center at least 24 pixels in from edge')
  display(name,v)
