from chain import *
from source import read,load
for book in FILES:
 out=[]
 for r in read(book):
  if r.kind!='P0':continue
  for i,t in enumerate(r.words[1:],1):
   prev=r.words[i-1]
   if not prev or not t or r.cuts[i-1]!='.':continue
   h,b=split(t,'unit')
   if h not in ('o','qo') or not b:continue
   predicted=int(prev.endswith('y'))
   error=int(h=='qo')^predicted
   base='o'+b
   assert 'q'*(predicted^error)+base==t
   out.append(dict(id=r.name+'.w'+str(i+1),prev=prev,word=t,base=base,residual=error))
 write(D/(book+'-layer.tsv'),out)
 print(book,len(out),sum(1-r['residual'] for r in out),Counter(r['word'].startswith('q') for r in out))
 for s in ['okedy','okeedy','okaiin','okal']:
  print(s,Counter((r['prev'].endswith('y'),r['word']) for r in out if r['base']==s))
