import six
from fit import *
def code(s):return tuple(list(signs).index(x) for x in s.split('.'))
short=code('d.a.i.i.n');long=code('o.t.ch.e.o.d.a.i.i.n')
c,r=corpus(2);save_rows=[]
for mode in ['withoutStandalone','withoutAll']:
 d=Counter({w:n for w,n in c.items() if w!=short and (mode=='withoutStandalone' or not any(w[i:i+5]==short for i in range(len(w)-4)))})
 for kind in ['blocks','slots']:
  m=six.Parts(d,1024,kind)
  for w in [short,long]:
   opts=sorted(m.options(w),reverse=True)
   save_rows.append([mode,sum(c.values())-sum(d.values()),kind,fmt(w),int(short in m.idx),' | '.join(map(fmt,opts[0][1])),opts[0][0]/m.score(w),sum(p for p,v in opts if short in v)/m.score(w)])
save('sensitivity','mode excluded model word inDictionary best posterior wholeDaiin',save_rows)
