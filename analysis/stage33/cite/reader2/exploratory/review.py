from explore import *
src=collections.defaultdict(list)
for c,w,t in source():
 if len(w)>=6:src[w].append((c,w))
 if t and len(w)>=2 and len(t[0])>=2:src[w+t[0]].append((c,w+'.'+t[0]))
def sub(s):
 for i in range(len(s)):
  for l in 'abcdefghijklmnopqrstuvwxyz':
   if l!=s[i]:yield s[:i]+l+s[i+1:]
def ed(s):
 for i in range(len(s)+1):
  if i<len(s):yield s[:i]+s[i+1:]
  for l in 'abcdefghijklmnopqrstuvwxyz':yield s[:i]+l+s[i:]
def look(alts):
 allx=collections.Counter(w for x in set(alts) for c,w in src.get(x,()))
 return ' '.join(x+(('x'+str(n)) if n>1 else '') for x,n in allx.items())
for q,w,z in queries:
 s=w+z
 if src.get(s): print(q,w+'.'+z,'=',look([s]));continue
 print(q,w+'.'+z,'s',look(sub(s)),'e',look(ed(s)))
