from source import *
from itertools import combinations,product
T=B/'link'
def short(s,t):
 if abs(len(s)-len(t))>1:return False
 if len(s)==len(t):return sum(u!=v for u,v in zip(s,t))<=1
 u,v=sorted([s,t],key=len)
 return any(v[:i]+v[i+1:]==u for i in range(len(v)))
def co(s,t):
 k=0
 for a,b in zip(s[::-1],t[::-1]):
  if a!=b:break
  k+=1
 return k
def positions(R):
 ids={};curr=[]
 for r in R:
  if r.start or curr and curr[-1].p!=r.p:curr=[]
  curr.append(r)
  if r.end:
   if curr[0].start:
    for j,d in enumerate(curr):ids[d.name]=f'{j+1}/{len(curr)}'
   curr=[]
 return ids
def pairs(R):
 for r in R:
  for i,(l,c,v) in enumerate(zip(r.words,r.cuts,r.words[1:])):
    if l and v and c in ('.',','):yield r,i,l,v
def readings(R,params):
 L=['ot'+m+'o'+w for m in ['eee','ee','ai','che','ech','ch'] for w in 'lsrn']
 W=[u+v for u in ['ai','oi'] for v in ['m','g','il','r','in','iin','l','n']]
 S={'oteeeonoiil','oteeeolaim','oteeeosaim','oteeeoloim','oteeeosoim','oteeolaim','oteeosaim','otaioloim'}
 grid={a+b for a in L for b in W}
 sharp=Counter();details=[]
 def add(typ,loc,v):sharp[typ]+=1;details.append(dict(**params,way=typ,locus=loc,form=v))
 for r,i,l,v in pairs(R):
  if l in L:
   add('starts',r.name,l+' '+v)
   if v in W:add('grid',r.name,l+' '+v)
  if abs(len(l)+len(v)-10)<=2 and any(short(l+v,s) for s in S):
   add('near',r.name,l+' '+v)
 for j,r in enumerate(R):
  for w in r.words:
   if w in S or w in grid:add('single',r.name,w)
   elif len(w)>=8 and any(short(w,s) for s in S):add('near_single',r.name,w)
  if j+1<len(R) and R[j+1].p==r.p and r.words[-1] in L and R[j+1].words[0] in W:
    add('wrap',r.name,r.words[-1]+' '+R[j+1].words[0])
 return details
def cat(R,params):
 pos=positions(R)
 D=[];sums=[]
 for mid in [True,False]:
  Y=[r for r in R if (not mid or pos.get(r.name)=='2/3') and len(r.words)>=2 and all(r.words[-2:]) and r.cuts[-1] in ['.',',']]
  stats=Counter()
  for a,b in combinations(Y,2):
    if a.p==b.p:continue
    stats['pairs']+=1
    x,y=[' '.join(r.words[-2:]) for r in [a,b]]
    if a.words[-1]==b.words[-1]:stats['last']+=1
    if not short(x,y):continue
    norm=int(re.sub('i+','i',x)==re.sub('i+','i',y))
    stats['near']+=1;stats['norm']+=norm;stats['literal']+=int(x==y)
    D.append(dict(**params,mid=int(mid),a=a.name,b=b.name,x=x,y=y,norm=norm))
  sums.append(dict(**params,mid=int(mid),lines=len(Y),**{s:stats[s] for s in ['pairs','last','near','norm','literal']}))
 return D,sums
def bridge(R,params):
 pos=positions(R);M=defaultdict(list)
 for r in R:
  for w in r.words:
   if len(w)>=5:M[w[-5:]].append((r,w))
 AB=[];stats=[]
 counts=Counter()
 # Multiple occurrences of common suffixes give the same site. Collapse before crossing.
 for r,i,u,v in pairs(R):
    if min(len(u),len(v))<5 or len(u)+len(v)<14:continue
    def pool(u):
     out=defaultdict(list)
     for a,x in M[u[-5:]]:
      if a.p!=r.p:out[(a.p,co(u,x),pos.get(a.name)=='2/3',bool(r.words[-1]) and r.words[-1]==a.words[-1])].append((a,x))
     return out
    av=pool(u);bv=pool(v)
    if not av or not bv or max(w[1] for w in av)+max(w[1] for w in bv)<14:continue
    seen=set()
    for (p,k,mid1,end1),(q,h,mid2,end2) in product(av,bv):
     if p==q or k+h<14:continue
     one=av[p,k,mid1,end1];two=bv[q,h,mid2,end2]
     c=len(one)*len(two)
     pref=int(k<len(u))+int(h<len(v))
     for threshold in range(14,min(17,k+h)+1):
      for cut in ('any','partial','prefix')[:pref+1]:
       key=threshold,cut
       counts[key,'links']+=c
       counts[key,'middle2']+=int(mid1 and mid2)*c
       counts[key,'end']+=int(end1 or end2)*c
       if key not in seen:counts[key,'sites']+=1;seen.add(key)
     if k+h>=17 and pref==2:
      for (a,x),(b,y) in product(one,two):
       AB.append(dict(**params,middle=r.name,index=i+1,u=u,v=v,a=a.name,x=x,b=b.name,y=y,k=k,h=h,
        pos=pos.get(r.name,'-'),pa=pos.get(a.name,'-'),pb=pos.get(b.name,'-'),end=int(end1 or end2)))
 for length in (14,15,16,17):
   for cut in ('any','prefix','partial'):
    stats.append(dict(**params,total=length,rule=cut,**{f:counts[(length,cut),f] for f in ('links','sites','middle2','end')}))
 return AB,stats
def main():
 allrows=defaultdict(list)
 for ed,join in product(FILES,[False,True]):
    R=[r for r in read(ed,join) if r.kind in ('P0','P1')]
    par=dict(ed=ed,join=int(join))
    allrows['read'].extend(readings(R,par))
    for section,Q in [('T',[r for r in R if r.q=='T']),('other',[r for r in R if r.q!='T'])]:
     params=dict(**par,section=section)
     if section=='T':
      D,S=cat(Q,params)
      allrows['tails'].extend(D);allrows['tailstats'].extend(S)
     D,S=bridge(Q,params)
     allrows['bridges'].extend(D);allrows['bridgestats'].extend(S)
 for k,o in allrows.items():write(T/(k+'.tsv'),o)
if __name__=='__main__':main()
