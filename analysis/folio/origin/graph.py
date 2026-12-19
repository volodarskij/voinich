from pathlib import Path
import sys,subprocess,re
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
def units(w):return re.findall('ckh|cth|cph|cfh|ch|sh|.',w)
def edit(a,b):
 x,y=units(a),units(b)
 d=[list(range(len(y)+1))]
 for i,u in enumerate(x,1):
  z=[i]
  for j,v in enumerate(y,1):z.append(min(d[-1][j-1]+(u!=v),1+min(d[-1][j],z[-1])))
  d.append(z)
 i,j=len(x),len(y);ops=[]
 while i+j:
  if i and j and d[i][j]==d[i-1][j-1]+(x[i-1]!=y[j-1]):
   i-=1;j-=1
   if x[i]!=y[j]:ops.append((i,x[i],y[j]))
  elif i and d[i][j]==1+d[i-1][j]:
   i-=1;ops.append((i,x[i],''))
  else:
   j-=1;ops.append((i,'',y[j]))
 z=x[:]
 for k,u,v in ops:
  assert not u or z[k]==u
  z[k:k+bool(u)]=[v] if v else []
 assert ''.join(z)==b
 return ops
def run(book):
 rows=[dict(q=r.q,page=r.p,id=r.name+'.w'+str(i+1),word=w) for r in read(book) if r.kind=='P0' for i,w in enumerate(r.words) if w]
 alpha=sorted({u for r in rows for u in units(r['word'])})
 data=''.join(r['page']+' '+''.join(chr(65+alpha.index(x)) for x in units(r['word']))+'\n' for r in rows)
 ans=subprocess.run(['/tmp/voynich_origin_dist'],text=True,input=data,capture_output=True,check=True).stdout.splitlines()
 assert len(rows)==len(ans)
 for i,(r,line) in enumerate(zip(rows,ans)):
  if not i or r['page']!=rows[i-1]['page']:start=i
  p,d,*near=map(int,line.split())
  parent=rows[start+p] if p>=0 else None
  ops=edit(parent['word'],r['word']) if parent else []
  assert not parent or len(ops)==d
  r.update(parent=parent['id'] if parent else '',source=parent['word'] if parent else '',gap=i-start-p if parent else 0,distance=d if parent else -1,ops=' '.join(str(k+1)+':'+(a or '∅')+'→'+(b or '∅') for k,a,b in ops),near=','.join(str(start+j) for j in near))
 write(D/(book+'-graph.tsv'),rows)
 print(book,len(rows),Counter(r['distance'] for r in rows))
if __name__=='__main__':
 for b in FILES:run(b)
 for a,b in [('cheedy','qokeedy'),('qokeedy','otedy')]:print(a,b,edit(a,b))
