from tip import *
def gen():
 out=[]
 for p in readmeasure('read'):
  boxes=[]
  f=fol(p['line'].split('.')[0])
  indices=[i for i,t in enumerate(f['lines'])if t[1].startswith('P')]
  idx=next(i for i,t in enumerate(f['lines'])if t[0]==p['line'])
  if idx not in indices:continue
  top=indices.index(idx)==0
  if not top:
   prev=indices[indices.index(idx)-1]
   boxes=[t[2]for t in f['glyphs'] if t[2] and f['words'][t[0]][1]==prev]
   if not boxes:continue
  base=f['lines'][idx][4]
  if not base or not base[4]:continue
  def room(k):
   t=next(z for z in source if z['sample']==p[k]);x=int(t['link'].split('/')[-4].split(',')[0])+81
   a,b,x0,x1,h,use,xm,half,c0,c1,c2,_=base
   mid=x+27
   if use and half:
    u=(mid-xm)/half;y=c0+c1*u+c2*u*u
   else:y=a+b*mid
   v=[t[3] for t in boxes if t[0]<x+55 and x<t[2]]
   return round((y-h-max(v))/h,3)if v else 99
  ra,rb=room('left'),room('right')
  out.append(dict(**p,top=int(top),room_a=ra,room_b=rb,atleast=int(rb>=ra),alt=int(rb>=ra-.5)))
 write(F/'space.tsv',out)
 tests=[]
 for kind in ['inside','word']:
  for label,check in [('all',lambda t:True),('atleast',lambda t:t['atleast']),('alt',lambda t:t['alt']),('atleast-lower',lambda t:t['atleast'] and not t['top']),('control-clear',lambda t:t['room_b']==99),('both-under-text',lambda t:max(t['room_a'],t['room_b'])<99)]:
   v=[r for r in out if r['kind']==kind and check(r)]
   tests.append(dict(kind=kind,check=label,n=len(v),long_a=sum(t['x']>=55 for t in v),long_b=sum(t['y']>=55 for t in v),diff=median([t['diff']for t in v] or [0])))
 write(F/'space_test.tsv',tests)
def images():
 ls=[]
 for name in ('f113r.25','f115v.13','f106r.4','f103r.21','f96v.1','f20r.5','f103r.1'):
  p=name.split('.')[0];v=fol(p)
  g=next(t[3]for t in v['lines'] if t[0]==name)
  ll=max(0,g[1]-135);x=max(0,g[0]-400)
  b=f"{x},{ll},{min(1999,v['width']-x)},{min(v['height']-ll,420)}"
  ls.append(('flourish/views/'+name,url(p,b,'1200,')))
 fetch(ls,'flourish/images.tsv')
if __name__=='__main__':
 source=load(F/'key.tsv')
 gen();images()
