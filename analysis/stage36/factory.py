from heads import *
import string,random
def make():
 rng=random.Random(36193)
 v=[r for r in voyn()if r.head[0]=='p']
 byv=defaultdict(list)
 for r in v:byv[r.group].append(r)
 vg=[g for g,rs in byv.items() if len(rs)>=4]
 values,_=recipes()
 source={k:[r for r in values if r.book==k]for k in ('bs1','b4')}
 count=Counter(w for ls in source.values() for r in ls for w in set(r.head.split()))
 def salient(r):
  return min(r.head.split(),key=lambda w:(count[w],-len(w)))
 def body(r):return ' '.join(r.body).split()[:50]
 modes=['rubric','damage','twins','final','noise','copy']*16+['real']
 rng.shuffle(modes)
 rows=[];key=[];items='ABCD'
 for no,mode in enumerate(modes):
  alphabet=list(string.ascii_letters);rng.shuffle(alphabet)
  letters=dict(zip(string.ascii_lowercase,alphabet[:26]))
  other=dict(zip(string.ascii_lowercase,alphabet[26:]))
  def encode(w):
   return ''.join(other[c] if mode=='twins'and rng.random()<.5 else letters[c]for c in w)
  for g in range(10):
   if mode=='real':
    a=rng.sample(byv[rng.choice(vg)],4)
    h=[r.head[1:]for r in a];b=[body(r)for r in a]
   else:
    src=source[rng.choice(['b4','bs1'])]
    start=rng.randrange(len(src)-12);a=rng.sample(src[start:start+12],4)
    b=[body(r)for r in a]
    h=[r.head.split()[-1] if mode=='final' else salient(r)for r in a]
    if mode=='damage':
     for i,w in enumerate(h):
      j=rng.randrange(1,len(w)-1) if len(w)>2 else 0
      h[i]=w[:j]+rng.choice(string.ascii_lowercase.replace(w[j],''))+w[j+1:]
    if mode in ('noise','copy'):
     for para in b:rng.shuffle(para)
     if mode=='noise':h=[salient(r)for r in rng.sample([e for e in src if e not in a],4)]
     else:h=[rng.choice([w for w in para if len(w)>=4]or para)for para in b]
   heads=['p'+t for t in h]
   order=rng.sample(range(4),4)
   for i in range(4):
    meta=dict(book=f'X{no+1:03d}',group=f'G{g+1:02d}',item=items[i])
    rows.append(dict(**meta,head=encode(heads[i]),body=' '.join(encode(w)for w in b[order[i]])))
    key.append(dict(**meta,mode=mode,target=items[order.index(i)]if mode!='noise' else '-',concept=h[i],entry=a[i].id,source=a[order[i]].id))
 write(C/'hide/input.tsv',rows);write(C/'address.tsv',key)
if __name__=='__main__':make()
