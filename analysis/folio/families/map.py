from pathlib import Path
import numpy as np,sys,itertools,re
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES,fol
families=[('ckh','cth'),('cph','cfh'),('ch','sh'),('k','t'),('p','f'),('ain','aiin','aiiin')]
which={t:i for i,g in enumerate(families) for t in g}
token=re.compile('|'.join(sorted(which,key=len,reverse=True))+r'|.')
def pos(j,n):
 return 'only' if n==1 else 'first' if j==0 else 'last' if j==n-1 else 'middle'
def run(book):
 rows=read(book);lines=defaultdict(list)
 for r in rows:
  if r.kind=='P0':lines[r.p].append(r.line)
 occ=[];freq=Counter();page=defaultdict(list)
 for r in rows:
  b=(fol(r.p) or {}).get('bifolio','?')
  y=pos(lines[r.p].index(r.line),len(lines[r.p])) if r.kind=='P0' else 'other'
  for j,w in enumerate(r.words):
   if not w:continue
   x=pos(j,len(r.words));parts=token.findall(w)
   if r.kind=='P0':page[r.p].append((parts,x,y))
   for i,t in enumerate(parts):
    if t not in which:continue
    z=pos(i,len(parts))
    occ.append(dict(sheet=b,page=r.p,line=r.line,kind=r.kind,word_index=j+1,word=w,unit=i+1,form=t,in_word=z,in_line=x,on_page=y))
    if r.kind=='P0':
     for axis,v in zip(['all','word','line','page'],['all',z,x,y]):freq[axis,v,t]+=1
 write(D/(book+'-map.tsv'),occ)
 write(D/(book+'-position.tsv'),[dict(axis=a,position=v,form=t,count=n) for (a,v,t),n in sorted(freq.items())])
 meta={d['page']:tuple(d[k] for k in ('language','hand','illustration')) for d in load(D.parent/(book+'.tsv'))}
 data={};groups=defaultdict(list)
 for d in load(D.parent/('structure/surfaces/'+book+'-sheets.tsv')):
  b=d['sheet'];u,a=d['outer'].split();v,c=d['inner'].split()
  data[b]=[page[a]+page[v],page[c]+page[u]]
  groups[meta[a]].append(b)
 print(book,len(occ),len(page),[freq['all','all',t] for t in which])
 axes=['global','word','line','page']
 def features(leaf):
  vec=defaultdict(Counter)
  for parts,x,y in leaf:
   for j,t in enumerate(parts):
    if t not in which:continue
    k=which[t];z=pos(j,len(parts))
    context=(parts[j-1] if j else '^',parts[j+1] if j+1<len(parts) else '$')
    for axis,v in zip(axes,['all',z,x,y]):vec[k,axis,v][t,context]+=1
  return vec
 out=[]
 for g in groups.values():
  if len(g)<2:continue
  for b in g:
   ref=[w for h in g if h!=b for leaf in data[h] for w in leaf]
   rf=features(ref);rw=Counter(''.join(p) for p,x,y in ref)
   fs=[features(l) for l in data[b]]
   for k,fam in enumerate(families):
    perms=list(itertools.permutations(fam))
    for axis in axes:
     for direction in (0,1):
      rules={};gain=0;total=0;changed=0
      for (kk,ax,v),counts in fs[direction].items():
       if (kk,ax)!=(k,axis):continue
       r=rf[k,axis,v]
       def score(pm):
        return sum((n*r[pm[fam.index(t)],ctx])**.5 for (t,ctx),n in counts.items())
       pm=max(perms,key=score)
       if pm==fam:continue
       rules[v]=dict(zip(fam,pm))
      for (kk,ax,v),counts in fs[1-direction].items():
       if (kk,ax)!=(k,axis):continue
       total+=counts.total()
       r=rf[k,axis,v]
       for (t,ctx),n in counts.items():
        new=rules.get(v,{}).get(t,t)
        if new!=t:changed+=n
        gain+=(n*r[new,ctx])**.5-(n*r[t,ctx])**.5
      leaf=data[b][1-direction]
      def convert(p,x,y):
       return ''.join(rules.get(['all',pos(i,len(p)),x,y][axes.index(axis)],{}).get(t,t) for i,t in enumerate(p))
      before=Counter(''.join(p) for p,x,y in leaf)
      after=Counter(convert(p,x,y) for p,x,y in leaf)
      def sim(c):return sum((n*rw[t])**.5 for t,n in c.items())/(len(leaf)*len(ref))**.5
      denom=sum(c.total() for (kk,ax,v),c in rf.items() if (kk,ax)==(k,axis))
      out.append(dict(sheet=b,family='/'.join(fam),axis=axis,train=direction+1,rule=' '.join(v+'='+','.join(d.values()) for v,d in rules.items()) or '-',tokens=total,changed=changed,context=gain/max(1,total*denom)**.5,word_pp=100*(sim(after)-sim(before))))
 write(D/(book+'-rules.tsv'),out)
 report=[];stats=[]
 for fam in families:
  for axis in axes:
   a=[r for r in out if r['family']=='/'.join(fam) and r['axis']==axis]
   q=np.array([r['sheet'][0] for r in a]);u=np.unique(q)
   s=(1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1))[:,np.searchsorted(u,q)]
   y=np.array([r['word_pp'] for r in a]);t=s@y/max(np.linalg.norm(y),1e-10)
   stats.append(t)
   report.append(dict(family='/'.join(fam),axis=axis,changed=sum(r['changed'] for r in a),better=sum(y>1e-9),worse=sum(y< -1e-9),mean_pp=y.mean(),p=np.mean(t>=t[0]-1e-9)))
 for r,t in zip(report,stats):r['p_max']=np.mean(np.max(stats,0)>=t[0]-1e-9)
 write(D/(book+'-summary.tsv'),report)
for book in FILES:run(book)
