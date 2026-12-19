from corpus import *
from itertools import combinations
LEX=set('lot lott loteg lodt pfund pfunt libra lb ℔ uncz untz untzen unzen unze mass maß mas mazz teil tail theil tayl stuck stucke stukch tag tage stund stunden handvoll hantvol handvol handtvol loffel leffel löffel'.split())
def matched(rows,key):
 c=Counter(w for p,l,s in rows for w in s if w)
 pool=set(c)-set(key)
 d=Counter()
 for w,v in key.items():d[v]+=c[w]
 result={}
 for v in sorted([2,3],key=lambda v:-d[v]):
  w=min(pool,key=lambda w:(abs(c[w]-d[v]),w));pool.remove(w);result[w]=v
 return result
def strong(r):return r['a']>=4 and r['spec']>=.2 and r['rate']>=.05 and r['multi']>=2
def tag(r):return r['side']+'_'+r['x']
def test(label,rows,key,levels='23',wrap=False,negative=False):
 global top,summary,window,inspect
 if negative:key=matched(rows,key)
 cfg=dict(book=label,levels=levels,wrap=int(wrap),negative=int(negative))
 ranking,hits,t=peak(rows,key,levels,wrap)
 rank2=sorted(ranking,key=lambda r:(-r['a'],r['side'],r['x']))
 for i,r in enumerate(ranking):
  top.append(dict(**cfg,rank=i+1,freq=rank2.index(r)+1,strong=int(strong(r)),**r))
  if levels=='23'and not negative and not wrap and (i<3 or strong(r) or rank2.index(r)<3):
   g=hits[(1 if r['side']=='R'else-1,r['x'])]
   for h in g:inspect.append(dict(book=label,rank=i+1,**h._asdict()))
 u=set();values=set();temp=defaultdict(list);pages=defaultdict(list)
 distinct=Counter();N=0;frq=Counter()
 for p,s in segments(rows,wrap):
  for j,(w,l,i) in enumerate(s):
   v=key.get(w,0)
   if not v or str(v)not in levels:continue
   frq[v]+=1
   ok=False
   for k in (-1,1):
    if 0<=j+k<len(s)and s[j+k][0]not in key:
     ext=s[j+2*k][0]if 0<=j+2*k<len(s) and s[j+2*k][0]not in key else ''
     ok=True;pages[p,k,s[j+k][0]].append((v,ext,l,i))
   if ok:u.add(p);N+=1;values.add(v)
   for a in range(max(0,j-3),min(j+1,len(s)-3)):
    pat=tuple(t[0]if z!=j else '*'for z,t in enumerate(s[a:a+4],a))
    temp[pat].append((p,l,i,w,v))
 for (p,k,x),g in pages.items():
  for (v,a,l,i),(y,b,m,j)in combinations(g,2):
   if v==y:continue
   distinct['pair']+=1
   if a and b:distinct['same'if a==b else 'diff']+=1
 cnt=other=0;loc=set()
 for pat,g in temp.items():
  if len({v for p,l,i,w,v in g})<2:continue
  cnt+=1;other+=int(len({p for p,l,i,w,v in g})>=2)
  for p,l,i,w,v in g:
   loc.add((p,l,i))
   window.append(dict(**cfg,pattern=' '.join(pat),p=p,l=l,i=i,w=w,v=v))
 def three(q):return ' '.join(map(tag,q[:3]))or '-'
 summary.append(dict(**cfg,places=N,pages=len(u),eligible23=int(N>=8 and len(u)>=2 and {2,3}<=values),
  f2=frq[2],f3=frq[3],top=three(ranking),by_count=three(rank2),strong=' '.join(tag(r)for r in ranking if strong(r)) or '-',
  lex=int(any(r['x']in LEX and r['side']=='R' for r in ranking[:3])),
  lex_count=int(any(r['x']in LEX and r['side']=='R' for r in rank2[:3])),
  pairs=distinct['pair'],same=distinct['same'],diff=distinct['diff'],frames=cnt,cross=other,tokens=len(loc),keys=','.join(w for w in key if key[w]in [2,3])))
def run():
 global top,summary,window,inspect
 top=[];summary=[];window=[];inspect=[]
 def main(id,rows,key):
  for lev in ['23','1234']:
   for wrap in [False,True]:test(id,rows,key,lev,wrap)
  test(id,rows,key,negative=True)
 for id in [*PILOT,*(x for x in CORE if x not in PILOT)]:main(id,list(tei(id)),NUM)
 for id in ['ZL','IT']:
  for k,kw in [('all',{}),('M',dict(only='M')),('T',dict(only='T')),('noM',dict(exclude='M')),('join',dict(join=True))]:
   main(id+'_'+k,list(ms(id,**kw)),fam())
 for name,a in [('ranking',top),('results',summary),('frames',window),('audit',inspect)]:write(D/(name+'.tsv'),a)
if __name__=='__main__':run()
