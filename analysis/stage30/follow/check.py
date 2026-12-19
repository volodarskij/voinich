from pathlib import Path
import sys,concurrent.futures,subprocess,collections
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from material import data,read
def load(t):
 p,l=t;d=data(p)
 if l:
  x,y,u,v=next(row[3] for row in d['lines'] if row[0]==p+'.'+str(l))
  url=d['service']+f'/{x-125},{y-95},{u-x+245},{v-y+195}/full/0/default.jpg'
 else:url=d['service']+'/full/!800,900/0/default.jpg'
 f=D/(p+'.jpg')
 if not f.exists():subprocess.run(['curl','-fsSL','--retry','3','--max-time','60',url,'-o',str(f)],check=True)
 return [p,str(l),url]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 info=list(pool.map(load,[('f87r',4),('f53r',7),('f93r',8),('f87v',0)]))
(D/'lines.tsv').write_text(''.join('\t'.join(row)+'\n' for row in info))
for book in ['ZL','IT']:
 rows=read(book,True)
 print(book)
 for r in rows:
  if r.name in ['f89r2.16','f89r2.17','f87r.4','f53r.7','f93r.8']:print(r.name,r.raw)
 labels={''.join(r.words) for r in rows if r.kind=='Lf' and all(r.words) and 4<=len(''.join(r.words))<=6}
 for group in ['H','!H']:
  lines=[r for r in rows if r.kind=='P0' and (r.ill=='H')==(group=='H')]
  acc=[]
  for r in lines:
   for w in sorted(labels):
    a,b=r.words[0],r.words[-1]
    if len(a)>2 and len(b)>len(w)-2 and a[:2]==w[:2] and b.endswith(w[2:]):
     if (w in r.words or any(r.words[i]+r.words[i+1]==w and r.cuts[i]=='.' and r.words[i] and r.words[i+1] for i in range(len(r.words)-1))):acc.append((r.name,w,a,b))
  print(group,len(lines),'both',acc)
