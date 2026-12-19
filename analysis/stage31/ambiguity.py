"""Optimistic union over diplomatic readings. Wildcards are independently unconstrained."""
from clique import *
def expand(s):
 m=re.search(r'\[([^][]+)\]',s)
 if m:
  for t in m[1].split(':'):yield from expand(s[:m.start()]+t+s[m.end():])
  return
 if ',' in s:
  for alt in ('','.'):yield from expand(s.replace(',',alt,1))
  return
 for w in s.split('.'):
  if w:yield w
def variants(b):
 d=defaultdict(set)
 for r in read(b):
  if r.kind!='P0' or r.p not in {l['picture'] for l in links}:continue
  t=re.sub('@[0-9]+;','?',r.raw)
  t=re.sub(r'<.*?>','.',t).replace('{','').replace('}','')
  for chunk in t.split('.'):
   for w in expand(chunk):
    for v in (w.replace("'",''),w.replace("'",'?')):
     if v:
      assert re.fullmatch('[a-z?]+',v),(r.name,v)
      d[r.p].add(v)
 return [d[l['picture']] for l in links]
def nodes(L,A):
 for i,(w,art) in enumerate(zip(L,A)):
  seen=set()
  for t in sorted(art):
   if len(w)!=len(t):continue
   rel=tuple(sorted(set((a,b) for a,b in zip(w,t) if b!='?')))
   if len(set(a for a,b in rel))==len(rel)==len(set(b for a,b in rel)) and rel not in seen:
    seen.add(rel);yield (i,w,t,-1,rel)
def main():
 L=ms()[0];A,C=map(variants,FILES)
 for b,arts in zip(['ZL','IT','union'],[A,C,[x|y for x,y in zip(A,C)]]):
  if b in FILES:
   for j in (True,False):assert all(set(x)<=y for x,y in zip(ms(b,j)[1],arts))
  for sel in [range(17),strong]:
   N=[z for z in nodes(L,arts) if z[0] in sel]
   print(b,len(sel),'nodes',len(N),'any',len({x[0] for x in N}),'maximum',len(clique(N)),[(links[i]['id'],t) for i,w,t,j,m in clique(N)])
   if sel==strong:print('all strong candidates',[(links[i]['id'],t) for i,w,t,j,m in N])
if __name__=='__main__':main()
