from lex import *
from PIL import Image
from scipy.optimize import minimize
from scipy.special import expit
from itertools import groupby
pairs=['rs','kt','ao','gm','oy','km']
def extract():
 rows=[]
 for p in sorted({r.p for r in read('ZL') if r.kind=='P0'}):
  path=D.parents[1]/'stage38/cache'/(p+'.jpg')
  if not path.exists():continue
  f=fol(p)
  with Image.open(path) as im:
   if im.size!=(f['width'],f['height']):continue
   img=np.array(im.convert('L'))
  def ink(box):
   x,y,u,v=box
   if min(u-x,v-y)<10:return
   j,i=np.where(img[y:v,x:u]<150)
   if len(i)<25:return
   grid=np.bincount(j*6//(v-y)*6+i*6//(u-x),minlength=36)/len(i)
   return u-x,v-y,y+j.mean(),grid
  for wi,gg in groupby(f['glyphs'],lambda g:g[0]):
   w=f['words'][wi];z,t,r=w[3:6];gs=list(gg)
   if not z or not t or len(z)!=len(t) or f['lines'][w[1]][1]!='P' or ''.join(g[1] for g in gs)!=z:continue
   pos=0
   for a,b in zip(gs,gs[1:]):
    pos+=len(a[1]);s=b[1]
    if a[1] not in ('o','a','e') or s not in set('rsktaogmy') or not a[2] or not b[2]:continue
    if z!=t and (z[:pos]+z[pos+1:]!=t[:pos]+t[pos+1:] or ''.join(sorted([s,t[pos]])) not in pairs):continue
    A=ink(a[2]);B=ink(b[2])
    if not A or not B:continue
    feat=[int(a[1]==c) for c in 'aoe']+[np.log(B[0]/A[1]),np.log(B[1]/A[1]),np.log(A[0]/A[1])]+list(B[3])
    rows.append(dict(p=p,q=f['quire'],id=w[0],pos=pos,a=a[1],z=s,t=t[pos],rf=r[pos] if r and r[:pos]+r[pos+1:]==z[:pos]+z[pos+1:] and len(r)==len(z) else '-',shift=(B[2]-A[2])/A[1],features=' '.join('%.6g'%v for v in feat)))
 write(D/'vertical.tsv',rows)
if __name__=='__main__':extract()
