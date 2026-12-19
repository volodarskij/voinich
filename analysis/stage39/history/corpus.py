from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from cambridge import *
from collections import namedtuple
import unicodedata
HIST=B.parent/'stage35/history'
CORE={r['id']:r for r in load(HIST/'sources.tsv')}
CAM='MS-ADD-09308'
PILOT=('w1','wo2',CAM)
NUM={i*'i'+end:i+1 for i in range(4) for end in ('i', 'j')}
def fam(prefix='da'):
 return {prefix+'i'*i+'n':1+i for i in range(4)}

def tei(id):
 if id==CAM:
  raw=loadtei(id)
  sha=next(t['sha256']for t in load(R/'cambridge.tsv')if t['id']==id)
 else:
  raw=gzip.decompress((HIST/'raw'/(id+'.xml.gz')).read_bytes());sha=CORE[id]['sha256']
 assert hashlib.sha256(raw).hexdigest()==sha
 body=ET.fromstring(raw).find('.//{*}body')
 lines=[];page='';line='';ser=0
 def visit(e):
  nonlocal page,line,ser
  tag=e.tag.split('}')[-1]
  if tag in ('note','am','del','fw','listTranspose','expunction'):return
  if tag=='g'and e.get('ref')=='#verbar':return
  if tag=='pb':
   page=e.get('n')or e.get('{http://www.w3.org/XML/1998/namespace}id') or '@'+str(ser)
   line=''
  if tag=='lb':
   ser+=1;line=e.get('n')or str(ser)
   lines.append((page,line,[]))
  if line and tag in ('gap','unclear'):
   lines[-1][2].append(' ⌧ ');return
  if line and e.text:lines[-1][2].append(e.text)
  for ch in e:
   visit(ch)
   if line and ch.tail:lines[-1][2].append(ch.tail)
 visit(body)
 for p,l,parts in lines:
  t=unicodedata.normalize('NFC',''.join(parts).lower().replace('ı','i').replace('ſ','s'))
  # Keep Arabic digits, special measures and ordinary words. Combining letters stay attached.
  words=[''if w=='⌧'else w for w in re.findall(r'1/2|[℥ʒ℈℔⌧]|[\w\u0300-\u036f]+',t)]
  yield p,l,words or ['']

def ms(id='ZL',join=False,exclude='',only=''):
 for r in read(id,join):
  if not r.kind.startswith('P') or r.q in exclude or (only and r.q not in only):continue
  words=[]
  for i,t in enumerate(r.words):
   if i and r.cuts[i-1] in ('<->','<~>'):words.append('')
   words.append(t)
  yield r.p,str(r.line),words

def segments(rows,wrap=False):
 p0=None;s=[]
 for p,l,words in rows:
  if p!=p0 or not wrap:
   if s:yield p0,s
   s=[]
  p0=p
  for i,x in enumerate(words):
   if x:s.append((x,l,i+1))
   else:
    if s:yield p0,s
    s=[]
 if s:yield p0,s
def ll(a,b,c,d):
 if a*d<=b*c:return 0.
 f=lambda n:n*math.log(n) if n else 0
 return 2*(sum(map(f,(a,b,c,d,a+b+c+d)))-sum(map(f,(a+b,c+d,a+c,b+d))))
Hit=namedtuple('Hit','p l i w v x ext')
def peak(rows,key,levels='23',wrap=False):
 vals=set(map(int,levels));freq=Counter();hits=defaultdict(list);n=Counter();t=Counter()
 # Denominator by direction. Drop values outside the target levels as possible anchors.
 for p,s in segments(rows,wrap):
  for j,(w,l,i) in enumerate(s):
   v=key.get(w,0)
   if v and v not in vals:continue
   for k in [-1,1]:
    if not 0<=j+k<len(s): continue
    x=s[j+k][0]
    if x in key:continue
    freq[k,x]+=1;n[k]+=1
    if not v:continue
    ext=s[j+2*k][0]if 0<=j+2*k<len(s)else ''
    hits[k,x].append(Hit(p,l,i,w,v,x,ext));t[k]+=1
 ranking=[]
 for (k,x),g in hits.items():
  a=len(g);b=t[k]-a;c=freq[k,x]-a;d=n[k]-a-b-c
  np=len(set(h.p for h in g))
  if np<2 or len(set(h.v for h in g))<2:continue
  ranking.append(dict(side='R'if k==1 else'L',x=x,a=a,b=b,c=c,d=d,pages=np,multi=len({h.ext for h in g if h.ext and h.ext not in key}),ll=round(ll(a,b,c,d),6),spec=round(a/(a+c),5),rate=round(a/(a+b),5),values=','.join(str(sum(h.v==v for h in g)) for v in sorted(vals))))
 ranking.sort(key=lambda r:(-r['ll'],-r['a'],r['side'],r['x']))
 return ranking,hits,t
if __name__=='__main__':
 for id in PILOT:
  rows=list(tei(id))
  for levels in ['23','1234']:
   r,hits,t=peak(rows,NUM,levels)
   print(id,levels,t,len(rows),len(set(p for p,l,s in rows)))
   print(*r[:5],sep='\n')
   for k in sorted(hits,key=lambda k:-len(hits[k]))[:6]:print(k,len(hits[k]),end=' ')
   print()
