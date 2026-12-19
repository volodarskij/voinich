from source import *
from dataclasses import dataclass
import numpy as np
from itertools import groupby
from statistics import median
pilot=('f79r','f83r')
def rightside(p):return fol(p)['bifolio']
PAGES=['f'+str(i)+s for i in range(75,85)for s in ('r','v')]
@dataclass
class Position:
 r:Row
 xl:float
 xr:float
 L:float
 R:float
 C:float
 kind:str
 @property
 def p(self):return self.r.p
 @property
 def key(self):return self.r.name
 def coord(self,e):return getattr(self,e if e in 'LR' else 'C')
def place(r,g,sc):
 if not g:return Position(r,*(np.nan,)*5,'missing')
 box,base=g[3:5]
 if base and base[2] is not None and base[3] is not None and base[4]:
  a,b,x0,x1,h,use,xm,half,c0,c1,c2,_=base
  def y(x):
   if use and half:
    u=(x-xm)/half
    return (c0+c1*u+c2*u*u-h/2)*sc
   return (a+b*x-h/2)*sc
  return Position(r,x0*sc,x1*sc,y(x0),y(x1),y((x0+x1)/2),'curve' if use else 'linear')
 if box:
  x0,y0,x1,y1=box
  return Position(r,x0*sc,x1*sc,*([(y0+y1)/2*sc]*3),'box')
 return Position(r,*(np.nan,)*5,'missing')
@lru_cache(None)
def panels(book='ZL',join=False,kind='P0'):
 data=defaultdict(list)
 for r in read(book,join):
  if r.q=='M' and (r.kind==kind or kind=='all' and r.kind.startswith('P')):data[r.p].append(r)
 res={}
 for p,rows in data.items():
  g=fol(p);lines={a[0]:a for a in g['lines']}
  res[p]=[place(t,lines.get(t.name),1050/g['width']) for t in rows]
 return res
def spacing(rows):
 return median(v.C-u.C for u,v in zip(rows,rows[1:]) if 7<v.C-u.C<65)
def locate(rows,focus,side):
 candidates=[(abs(u.coord(side)-focus),j)for j,u in enumerate(rows) if np.isfinite(u.coord(side))]
 if not candidates:return None,np.inf
 d,j=min(candidates)
 return j,d/spacing(rows)
def span(rows):
 return [dict(id=u.key,p=u.p,bi=rightside(u.p),kind=u.r.kind,first=int(u.r.start),last=int(u.r.end),source=u.kind,
             xl=round(u.xl,2),xr=round(u.xr,2),L=round(u.L,2),R=round(u.R,2),C=round(u.C,2),raw=u.r.raw)for u in rows]
if __name__=='__main__':
 write(B/'layout.tsv',[a for rows in panels(kind='all').values() for a in span(rows)])
 for p,rows in panels().items():
  print(p,len(rows),round(spacing(rows),1),[u.key for u in rows if not np.isfinite(u.C)],
    [v.key for u,v in zip(rows,rows[1:]) if v.C<=u.C])

