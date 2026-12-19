from source import *
import xml.etree.ElementTree as ET
import gzip,unicodedata as ud
H=B/'history'
def parse(s):
 root=ET.fromstring(gzip.decompress((H/'raw'/(s+'.xml.gz')).read_bytes()))
 def name(e):return e.tag.split('}')[-1]
 rows=[];pg='';n=0;tokens=[]
 def add(v,mode):
  nonlocal n
  if not v:return
  for c in v:
   if not rows:continue
   if c.isspace() and mode!='am':
    if rows[-1][-1] and rows[-1][-1][-1]:rows[-1][-1].append([])
   elif mode=='am' or c.isalpha() or ud.category(c).startswith('M') or c=='?':
    rows[-1][-1][-1].append((c,mode))
 def walk(e,mode):
  nonlocal pg,n
  tag=name(e)
  if tag in ('del','note','fw','listTranspose'):return
  if tag in ('supplied','gap','unclear','expan'):add(' ? ','');return
  if tag=='pb':pg=e.get('n','')
  if tag=='lb':
   n+=1;rows.append((n,pg,e.get('n',''),[[]]))
  if tag=='seg': add(' ','')
  if tag=='w':mode='broken'
  if tag in ('ex','am') and mode!='broken':mode=tag
  add(e.text,mode)
  for z in e:
   walk(z,mode);add(z.tail,mode)
  if tag=='seg':add(' ','')
 walk(root.find('.//{*}body'),'')
 def norm(w):
  return ''.join(t for t in ud.normalize('NFD',w.lower().replace('ſ','s')) if t.isalpha() or t=='?')
 out=[]
 for k,p,l,line in rows:
  words=[]
  for group in line:
   if not group:continue
   if any(m=='broken' for _,m in group):words.append(('','','',0));continue
   full=norm(''.join(c for c,m in group if m!='am'))
   if '?' in full:words.append(('','','',0));continue
   if not full: continue
   word=''.join(c.lower() if m=='am' else norm(c) for c,m in group if m!='ex')
   short=int(any(m=='am' for c,m in group) and any(m=='ex' for c,m in group))
   if any(m=='am' or m=='ex' for c,m in group) and not short:words.append(('','','',0));continue
   words.append((full,word,norm(''.join(c for c,m in group if m=='ex')),short))
  out.append([s,str(k),p,l,words])
 return out
def dump():
 records=[]
 with open(H/'rows.jsonl.gz','wb') as f:
  with gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as g:
   for r in load(H/'sources.tsv'):
    rows=parse(r['id'])
    assert len(rows)<=int(r['lb'])
    rec=[x for *_,line in rows for x in line]
    records.append(dict(book=r['id'],rows=len(rows),parsed=sum(bool(x[0]) for x in rec),abbreviated=sum(x[-1] for x in rec),invalid=sum(not x[0] for x in rec)))
    g.write(('\n'.join(json.dumps(a,ensure_ascii=False)for a in rows)+'\n').encode())
 write(H/'audit.tsv',records)
def readrows():
 with gzip.open(H/'rows.jsonl.gz','rt') as f:
  for line in f:yield json.loads(line)
if __name__=='__main__':dump()
