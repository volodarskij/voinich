from pairs import *
from extract import readrows
import string,random
R=random.Random(3502)
K=B/'control'
def german(unabr=True):
 prev=None
 for s,k,p,l,ws in readrows():
  if prev:
   z,num,page,line,seq=prev
   if len(seq)>=5:
    for i,(w,form,ex,short) in enumerate(seq[1:],1):
     if not w:continue
     last=i==len(seq)-1
     rt=(ws[0][1] if ws and z==s and p==page else '') if last else seq[i+1][1]
     yield Token(f'{z}.{num}.{page}.{line}.w{i+1}',z,z,(page,form),w,form,int(last),seq[i-1][1],rt,short)
  prev=s,k,p,l,ws
def create():
 origins=['german','base','all']
 tasks=[(o,m,i)for o in origins for i in range(4) for m in ['plain','random','style'] for j in range(4)]+[('base','real',4)]
 R.shuffle(tasks)
 a=list(corpus())
 choice=['die','der','den','dem']
 pools=[list(x for x in german() if x.target in choice and not x.short),[x for x in a if x.base=='da'],a]
 teach=[];test=[];key=[];refs=[];alphabet=string.ascii_lowercase
 for h,(o,m,i) in enumerate(tasks):
  batch=f'B{1+h:03d}';packet=f'S{h+1:03d}'
  opts=choice if o=='german' else list(T)
  names=opts if o=='german' else ['da'+s for s in opts]
  src=[t for t in pools[origins.index(o)] if t.left and t.right]
  ids=sorted({x.group for x in src})
  for _ in range(100):
   R.shuffle(ids)
   work=set(ids[:len(ids)//2])
   tr=[t for t in src if not t.end and t.group in work and t.target in opts]
   te=[t for t in src if t.end and t.group not in work]
   by=[[x for x in te if x.target==v] for v in opts]
   if min(map(len,by))>=5:break
  assert min(map(len,by))>=5
  if m=='real':
   tr=[x for x in src if not x.end and x.target in opts];by.append([x for x in src if x.end and x.target=='m'])
  symbols=sorted(set(''.join(names)+''.join(t.left+t.right for t in src)))
  letters=list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
  R.shuffle(letters)
  # A single character always replaces the same character inside one packet.
  def anon(v):return v.translate(trans)
  trans=str.maketrans(dict(zip(symbols,letters)))
  assert len(symbols)<=len(letters)
  train=[]
  for t in tr:
   train.append((anon(t.left),anon(names[opts.index(t.target)]),anon(t.right)))
  R.shuffle(train)
  for j,(l,y,r) in enumerate(train):
   teach.append(dict(batch=batch,set='-',item=1+j,left=l,form=y,right=r))
  def draw(v):
   return R.sample(v,min(len(v),45))+R.choices(v,k=max(0,45-len(v)))
  templates=draw(by[i]);R.shuffle(templates)
  pool=sum(by[:4],[])
  for j,t in enumerate(templates):
   if m in ('real','plain'):u=v=t
   elif m=='random':u=R.choice(R.choice(by[:4]));v=R.choice(R.choice(by[:4]))
   else:
    u=R.choice([y for y in pool if t.left[-1]==y.left[-1]])
    v=R.choice([y for y in pool if t.right[0]==y.right[0]])
   test.append(dict(batch=batch,set=packet,item=1+j,left=anon(u.left),form='?',right=anon(v.right)))
   refs.append(dict(batch=batch,item=1+j,pattern=t.id,left=u.id,right=v.id))
  enc=list(map(anon,names))
  key.append(dict(batch=batch,set=packet,origin=o,mode=m,hidden=opts[i] if i<4 else 'm',style=enc[i] if i<4 else '?',answer=enc[i] if m=='plain' else ('?' if m=='real' else '-'),unique=len(set(x.id for x in templates)),**dict(zip(['A','B','C','D'],enc))))
 write(K/'key.tsv',key);write(K/'refs.tsv',refs)
 write(K/'packet/train.tsv',teach);write(K/'packet/test.tsv',test)
if __name__=='__main__':create()
