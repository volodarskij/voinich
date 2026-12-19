from source import *
import random
def download():
 fetch([('link/row100',url('f100r','235,45,1385,655')),('link/row89',url('f89v2','680,20,2930,1320','1560,'))],'link/chips.tsv')
 fetch([('link/row2',url('f89v2','650,1410,2770,1190','1400,'))],'link/chips2.tsv')
 src={'f100r.1':('f24r','test','302,144,412,650'),'f100r.2':('f24r','test','615,120,479,584'),
      'f89v2.5':('f30r','test','2460,202,449,816'),'f89v2.3':('f30r','aux','1177,183,795,810'),
      'f89v2.14':('f30r','aux','2790,1410,950,751'),
      'f102r2.21':('f18v','control','5380,2360,1150,1200'),'f102r2.22':('f23r','control','6500,2350,1480,1210'),
      'f102v2.14':('f36r','control','1680,788,535,405'),'f89v2.6':('f48v','control','2910,221,775,945')}
 candidates=['f24r','f30r','f96v','f23r','f18v','f36r','f48v','f44r','f1v','f53r']
 rng=random.Random(38491);rng.shuffle(candidates);ls=list(src);rng.shuffle(ls)
 pair=[];key=[];ids={}
 for i,p in enumerate(candidates,1):
  name=f'H{i:02d}';ids[p]=name
  pair.append(('link/pics/'+name,url(p,w='!800,950')))
 for i,p in enumerate(ls,1):
  k,q,r=src[p];name=f'R{i:02d}'
  pair.append(('link/pics/'+name,url(p.split('.')[0],r,'!620,550')))
  key.append(dict(sample=name,locus=p,part=q,expected=ids[k],page=k))
 write(B/'link/key.tsv',key);write(B/'link/candidates.tsv',[dict(id=name,p=p)for p,name in ids.items()])
 fetch(pair,'link/photos.tsv')
 targets=[]
 for p,n in [('f18v',7),('f23r',9),('f102r2',18),('f102r2',21),('f23v',7),('f89v1',10),('f104v',11),('f103r',37),('f103r',53),('f22v',8),('f3r',16)]:
  f=fol(p);name=p+'.'+str(n);g=next(k[3] for k in f['lines'] if k[0]==name)
  if not g:continue
  x,y=max(0,g[0]-40),max(0,g[1]-65)
  region=','.join(str(z)for z in [x,y,min(g[2]+65,f['width'])-x,min(g[3]+70,f['height'])-y])
  if name=='f102r2.21':region='5760,2490,491,311' # box in atlas omits left part
  targets.append(('link/views/'+name,url(p,region,'!1520,330')))
 fetch(targets,'link/views.tsv')
if __name__=='__main__':download()
