from source import *
from witness.corpus import corpus,basic
import string,random
C=B/'code'
def real(edition='ZL',join=False):
 d=defaultdict(list);items=[]
 for r in read(edition,join):
  if r.kind not in ('P0','P1'):continue
  for i,w in enumerate(r.words[:-5]):
   if not w or len(w)<3 or not all(r.words[i:i+6]):continue
   loc=r.name+'.w'+str(i+1);b=r.words[i+1:i+6]
   if i:d[w].append((loc,w,b))
   elif r.start and w[0]in 'pf'and len(w)>=4:items.append((loc,w,b))
 return [(a,d[a[1][1:]],d['k'+a[1][1:]]+d['t'+a[1][1:]])for a in items if d[a[1][1:]] and (d['k'+a[1][1:]]or d['t'+a[1][1:]])]
def letters(s):
 return ''.join(t for t in s.replace('ß','ss') if t in string.ascii_lowercase)
def prepare(left='b4.',right='w1.',docs=None):
 if docs is None:docs=corpus()
 ws={};refs=defaultdict(list);possible=[]
 for k,row in docs.items():
  if not k.startswith((right,left)):continue
  for i in range(7):
   v=[letters(basic(z.expanded))for z in row[i:i+6]]
   x=letters(row[i].norm)
   if not all(v)or len(x)<3:continue
   ws[k,i]=(k+'.'+str(i+1),x,v[1:])
   if k.startswith(right):refs[x].append((k,i))
 for t in load(B/'witness/pairs.tsv'):
  a,b=t['a'],t['b']
  if not (a.startswith(left) and b.startswith(right)):continue
  for i in range(7):
   if (a,i)not in ws or (b,i)not in ws:continue
   k,y=ws[a,i],ws[b,i]
   if k[1]!=y[1]:continue
   other=[ws[v] for v in refs[k[1]] if v[0]!=b]
   if len(set(t[0].rsplit('.',1)[0]for t in other))>=2:
    possible.append((k,y,other))
 return possible
def make():
 rng=random.Random(37892);v=real();book=prepare()
 print('historical',len(book),'base words',len(set(a[1] for a,y,other in book)),'Voynich',len(v))
 modes=['carry','twin','one','noise','copy']*16+['real']
 rng.shuffle(modes);rows=[];key=[];tables=[]
 for i,mode in enumerate(modes,1):
  name=f'K{i:02d}';abc=list(string.ascii_letters);rng.shuffle(abc)
  enc={x:abc[j]+(abc[j+26]if mode=='twin'else '') for j,x in enumerate(string.ascii_lowercase)}
  def code(x):return ''.join(rng.choice(enc[c]) for c in x)
  if mode!='real':
   for k,w in enc.items():tables.append(dict(book=name,plain=k,code=w))
  batch=rng.sample(v if mode=='real'else book,24)
  bits=[rng.randint(0,1)for _ in range(24)]
  for j,(a,b,c) in enumerate(batch,1):
   if mode=='real':
    pos,head,ctx=a;pair=[rng.choice(b),rng.choice(c)]
    target='?';matched='?'
   else:
    pos,tail,ctx=a;head='p'+tail
    other=rng.choice(c);third=rng.choice([z for z in c if z[0].rsplit('.',1)[0]!=other[0].rsplit('.',1)[0]])
    x=b
    if mode=='one':x=(b[0]+'+'+third[0],tail,b[2][:1]+third[2][1:])
    if mode=='noise':x=third
    if mode=='copy':
     order=rng.sample(range(5),5);rnd=rng.sample(range(5),5)
     ctx=[ctx[z]for z in order]
     x=(b[0],tail,[b[2][z]for z in order])
     other=(other[0],tail,[other[2][z]for z in rnd])
    bit=bits[j-1] if mode not in ('copy','noise')else rng.randint(0,1)
    pair=[x,other]if bit==0 else [other,x]
    pair[1]=(pair[1][0],rng.choice('kt')+tail,pair[1][2])
    target=str(bit)if mode not in ('copy','noise')else '?'
    matched=str(bit)if mode!='noise' else '?'
   cases=[0,1];rng.shuffle(cases);left,right=[pair[t]for t in cases]
   fmt=lambda w,x:' '.join(code(t)for t in [w]+x)
   info=dict(book=name,item=f'{j:02d}')
   rows.append(dict(**info,query=fmt(head,ctx),A=fmt(*left[1:]),B=fmt(*right[1:])))
   key.append(dict(**info,mode=mode,target=target,origin=matched,add='AB'[cases.index(0)],pos=pos,A=left[0],B=right[0],head=head,word0=pair[0][1],word1=pair[1][1],context=' '.join(ctx),a_next=' '.join(left[2]),b_next=' '.join(right[2])))
 write(C/'hide/text.tsv',rows);write(C/'key.tsv',key);write(C/'alphabet.tsv',tables)
if __name__=='__main__':make()
