from layout import *
from pathlib import Path
import xml.etree.ElementTree as ET
import unicodedata as ud
import gzip,hashlib
from dataclasses import dataclass
C=B/'clue'
@dataclass
class Entry:
 book:str
 group:str
 block:str
 id:str
 head:str
 body:list
 def row(self):return dict(book=self.book,group=self.group,block=self.block,id=self.id,head=self.head,body=' | '.join(self.body))
def norm(x):
 s=''.join(c for c in ud.normalize('NFD',x.lower().replace('ſ','s')) if not ud.combining(c))
 return ' '.join(re.findall('[a-z]+',s))
def parse(key,strict=False):
 src=gzip.decompress((C/'orig'/(key+'.xml.gz')).read_bytes())
 assert next(r['sha256']for r in load(C/'sources.tsv')if r['id']==key)==hashlib.sha256(src).hexdigest()
 root=ET.fromstring(src).find('.//{*}body')
 p='';n='';current=None;results=[]
 def tag(e):return e.tag.rsplit('}',1)[-1]
 def push(t,mode):
  nonlocal current
  if t and current!=None and t.strip() and 'p' not in current:current.update(p=p,n=n)
  if t and current is not None:current[mode]+=t
 def walk(e,mode='body'):
  nonlocal p,n,current
  t=tag(e);outer=t=='seg' and current is None
  if t=='seg' and not outer and e.get('type')in ('heading','heding'):
   if not strict:mode='head'
   push(' ','head')
  if outer:
   current=dict(head='',body='',marks=[],notes=[])
  if t=='pb':p=e.get('n','')
  if t=='lb':
   n=e.get('n','')
   push('\x1e',mode)
   if current is not None and not current.get('n'):current.update(n=n,p=p)
  if t=='note':
   if current is not None and e.get('{http://www.w3.org/XML/1998/namespace}lang')=='de':current['notes'].append(''.join(e.itertext()))
   return
  if t=='g' and e.get('ref')=='#para':
   if current is not None:current['marks'].append(p+'.'+n)
   return
  if t in ['am','fw','del','listTranspose','gap','supplied','unclear']:return
  if t=='hi' and e.get('style')=='heading':mode='head'
  push(e.text,mode)
  for a in e:
   walk(a,mode)
   push(a.tail,mode)
  if outer:
   results.append(current);current=None
 walk(root)
 return results
def recipes(strict=False):
 out=[];audit=[]
 for key in ['b4','bs1','m5','w4']:
  rows=parse(key,strict)
  for j,r in enumerate(rows):
   page=r.get('p','');n=r.get('n','')
   title=norm(r['head'])
   body=[norm(w)for w in r['body'].split('\x1e')if norm(w)]
   if key=='m5':
    m=re.findall(r"Blattrand.*?'([^‘']+)[‘']",' '.join(r['notes']))
    title=norm(m[0]) if m else ''
   if key=='w4':
    title=''
    if body and r['marks']:
     title,*s=body[0].split()
     body[0]=' '.join(s)
     body=[b for b in body if b]
   id=f'{key}.{j+1}.{page}.{n}'
   audit.append(dict(id=id,p=page,ln=n,marks=' '.join(r['marks']),nbody=sum(len(w.split())for w in body),head=title,notes=' '.join(r['notes']) if key=='m5'else ''))
   if title and sum(len(w.split()) for w in body)>=10:
    out.append(Entry(key,key+'.'+page,key,id,title,body))
 return out,audit
if __name__=='__main__':
 v,z=recipes()
 write(C/'recipe.tsv',[x.row()for x in v]);write(C/'tei.tsv',z)
 print(Counter(x.book for x in v))
 for key in ['b4','bs1','m5','w4']:
  a=[x for x in v if x.book==key];print([(x.id,x.head)for x in a[:6]])
  print(len(set(x.group for x in a)),Counter(Counter(x.group for x in a).values()))

