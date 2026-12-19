from test import *
from math import comb
import re
def chance(ls):
 by=Counter()
 for q,d in ls:by[q]+=d
 k=sum(by.values());num=0
 for signs in product([-1,1],repeat=len(by)):
  num+=sum(s*v for s,v in zip(signs,by.values()))>=k-1.e-9
 return num/2**len(by)
def allfolds(which):
 records,x=grp(which)
 pages=defaultdict(set);sheets=defaultdict(set);photos=defaultdict(set);data=defaultdict(list);text=defaultdict(set)
 short=lambda p:re.match(r'f\d+[rv]',p)[0]
 for i,t in enumerate(records):
  k=short(t['p']);sh=t['sheet']
  data[k,t['g']].append(i);pages[sh].add(k);sheets[sh].add(k[:-1]);photos[sh].add((k,fol(t['p'])['service']))
 for r in read():
  if r.kind.startswith('P')and r.q in ('OQS' if which=='extra' else 'ABCDEFGMT'):text[short(r.p)]|=features([r],6)
 good={sh:sorted(v,key=lambda p:int(p[1:]))for sh,v in sheets.items()if len(pages[sh])==4}
 out=[];untruth=[]
 for h in ['hinge','hinge_o','grid','box','stroke','contrast','background','dark','text6']:
  if h!='text6':s=simple(transform(x,h.split('_')[0]),data)
  def score(A,B,gs):
   if h=='text6':return cosine(text[A],text[B])
   return sim(s,A,B,gs)
  for sh,(a,b)in sorted(good.items()):
   def fun(a,b):
    ids=[a+'r',a+'v',b+'r',b+'v']
    gs=[g for g in (['o'] if h=='hinge_o' else symbols)if all((p,g)in data for p in ids)]
    assert gs
    outer,inner,b1,b2,l1,l2=[score(ids[i],ids[j],gs)for i,j in [(0,3),(1,2),(0,1),(2,3),(0,2),(1,3)]]
    F=outer+inner;V=b1+b2;L=l1+l2
    return dict(a=a,b=b,letters=len(gs),F=F,B=V,L=L,face=int(F>max(V,L)),FB=vote(F-V),FL=vote(F-L),inner=vote(inner-outer),d=inner-outer,dFB=F-V,dFL=F-L)
   other=[k for s0,us in good.items() if s0[0]==sh[0] and s0!=sh for k in us]
   # Comparisons of the same hand and language whenever available.
   def hand(p):return next(iter(set(attrs[p])))if len(set(attrs[p]))==1 and all('-'not in x for x in attrs[p])else None
   other=[k for k in other if hand(k) and hand(k)==hand(a)==hand(b)]
   actual=fun(a,b)
   alts=[fun(u,v)for u in (a,b)for v in other]
   for tag in ['dFB','dFL']:
    actual[tag+'_rank']=mean(vote(actual[tag]-t[tag])for t in alts)if alts else ''
   out.append(dict(set=which,method=h,sheet=sh,cameras=len({c for p,c in photos[sh]}),shared=int(len({c for p,c in photos[sh]})<len(photos[sh])),center=int(abs(int(a[1:])-int(b[1:]))==1 or sh=='T6'),**actual))
 return out
attrs=defaultdict(list)
for r in read():
 if r.kind.startswith('P'):attrs[re.match(r'f\d+',r.p)[0]].append((r.lang,r.hand))
def main():
 rows=allfolds('all')+allfolds('extra');write(D/'face.tsv',rows)
 summary=[]
 for h in dict.fromkeys(t['method']for t in rows):
  sets=dict(original=lambda t:t['set']=='all',strict=lambda t:t['set']=='all'and t['sheet']!='T2',open=lambda t:t['set']=='all'and not t['center'],herb=lambda t:t['sheet'][0]in'ABCDEFG',MT=lambda t:t['sheet'][0]in'MT',extra=lambda t:t['set']=='extra',separate=lambda t:t['set']=='extra'and not t['shared'])
  for v,k in sets.items():
   ls=[r for r in rows if r['method']==h and k(r)]
   if not ls:continue
   res=dict(method=h,subset=v,n=len(ls),face=sum(r['face']for r in ls),binding=sum(r['B']>max(r['F'],r['L'])for r in ls),position=sum(r['L']>max(r['B'],r['F'])for r in ls))
   for a in ('FB','FL','inner','dFB_rank','dFL_rank'):
    z=[(r['sheet'][0],r[a]-.5)for r in ls if r[a]!='']
    res[a]=round(.5+mean(d for q,d in z),6)if z else ''
    res[a+'_p']=round(chance(z),7)if z else ''
   summary.append(res)
 write(D/'side.tsv',summary)
if __name__=='__main__':main()
