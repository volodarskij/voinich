from explore import *
src=collections.defaultdict(list)
for c,line in lines:
 for p in line.split('#'):
  ws=re.split('[.,]',p)
  for i,w in enumerate(ws):
   if 8<=len(w)<=12:src[w].append((c,w))
   if i+1<len(ws) and 3<=len(w)<=6 and 3<=len(ws[i+1])<=6 and len(w+ws[i+1])>=8:src[w+ws[i+1]].append((c,w+'.'+ws[i+1]))
   for j in [2,3]:
    ss=ws[i:i+j]
    if len(ss)==j:
     for k in range(1,len(ss)):
      l=','.join(ss[:k]);r=','.join(ss[k:])
      if (l+'.'+r in p or l+','+r in p) and (',' in l+r):
       src[(l+r).replace(',','')].append((c,l+'.'+r))
mapping=['ao','rs','lr','kt','ly','de','pf','in','cs','oy','td','ls','dg','dy','pt','eo','ck','sd']
def sub(s,opts):
 for i,c in enumerate(s):
  for m in opts:
   if c in m:yield s[:i]+m.replace(c,'')+s[i+1:]
def match(w,z,pool):
 return [(t,x) for x in pool for c,t in src.get(x,()) if (not '.' in t or t.replace(',','').index('.')==len(w))]
for q,w,z in queries:
 s=w+z
 opts=set(sub(s,mapping))
 cand=match(w,z,[s]) or match(w,z,opts)
 if cand and any(',' in t for t,x in cand):
  print(q,w+'.'+z,cand)
 if not cand:
  cc=match(w,z,set(y for x in opts for y in sub(x,mapping[:9])))
  print(q,w+'.'+z,counts[w],counts[z],(len(cc) if len(cc)>5 else cc))
