from pathlib import Path
import json, re, collections, zipfile, csv, hashlib
root=Path(__file__).resolve().parent
arch=root/'../../stage30/refs/explorer.zip'
sources={'ZL':root/'../../../data/ZL3b-n.txt','RF':root/'RF1b-e.txt','IT':root/'../../stage27/IT2a-n.txt'}
def read_ivtff(path):
 lines=[]
 for raw in path.read_text('latin1').splitlines():
  m=re.match(r'^<(f[^.]+\.\d+),([^>]+)>\s*(.*)',raw)
  if not m:continue
  locus,kind,body=m.groups()
  body=re.sub('<[^>]*>','',body.replace('<->','.'))
  words=[t for t in re.split(r'[.,\s]+',body) if t]
  lines.append((locus,kind,words))
 return lines
def each():
 with zipfile.ZipFile(arch) as zp:
  for key in sorted(zp.namelist()):
   if '/folio/' in key and key.endswith('.json'):yield json.loads(zp.read(key))
def outside(l):return not re.match('f(?:57|66)[rv]',l)
def is_one(w):return re.fullmatch(r'(@\d+;|[a-zA-Z?]|ch|sh|c[ktfp]h|\[[a-z?:]+\])',w)
def save(filename, rows, header=None):
 with open(root/filename,'w') as f:
  wr=csv.writer(f,delimiter='\t',lineterminator='\n')
  if header:wr.writerow(header.split())
  wr.writerows(rows)
if __name__=='__main__':
 for src,p in sources.items():
  print(src,p.open(encoding='latin1').readline().strip(),hashlib.sha256(p.read_bytes()).hexdigest())
  rows=read_ivtff(p)
  print(len(rows),len({l.split('.')[0] for l,_,_ in rows}))
  rare=collections.Counter(w for _,_,ws in rows for w in re.findall('@[0-9]+;',' '.join(ws)))
  print(rare)
  print('172',[(l,w)for l,k,ws in rows for w in ws if '@172;' in w])
  singles=[(l,ws[0]) for l,k,ws in rows if len(ws)==1 and is_one(ws[0]) and outside(l)]
  print('singles',len(singles),singles[:80])
  print('c',[(l,ws[i:i+2]) for l,k,ws in rows for i,w in enumerate(ws) if w=='c' and outside(l)])
  print('c-next',[(l,ws,n,ng) for (l,k,ws),(n,_,ng) in zip(rows,rows[1:]) if ws==['c'] and l.split('.')[0]==n.split('.')[0]])
  print('rare outside',sum(len(re.findall('@[0-9]+;',' '.join(ws))) for l,k,ws in rows if outside(l)))
  print('question',sum(1 for l,k,ws in rows for w in ws if w=='?' and outside(l)))
 pages=list(each())
 print('pages',len(pages))
 for d in pages:
  if d['folio']=='f66r':
   print(d['words'][25:40],d['glyphs'][23:25])
 rare=collections.Counter(g[1] for d in pages for g in d['glyphs'] if '@' in g[1] and outside(d['folio']))
 print('glyphs',rare)
