from grade import *
def add(data,existing):
 # Score exactly as if adding a single foreign book to the 81 frozen ones.
 book='external';a=rd.Reader({book:data})
 a.counts.update(existing.counts)
 t=a.tests[book]
 obs=a.patterns[book];rev=rd.trigrams([rd.tails(row,a.maps[book])for _,row in data],True)
 t['direct']=sum(existing.counts[z]for z in obs);t['reversed']=sum(existing.counts[z]for z in rev)
 t['meaning']=int(t['long_signal']and t['direct']-t['reversed']>5*len(existing.tests))
 return book,a
def run():
 existing=rd.trained();docs=corpus();res=[];cases=[];sources=[]
 pairs=Counter((r['a'].split('.')[0],r['b'].split('.')[0])for r in load(B/'witness/pairs.tsv'))
 for index,(left,right)in enumerate(sorted(pairs)):
  if {left,right}&{'b4','w1'}:continue
  if pairs[left,right]*7<24:continue
  allowed={k:v for k,v in docs.items()if k.split('.')[0]in (left,right)}
  src=prepare(left+'.',right+'.',allowed)
  tag=left+'-'+right
  sources.append(dict(pair=tag,n=len(src),used=int(len(src)>=24)))
  if len(src)<24:continue
  rng=random.Random(3701789+index)
  chosen=rng.sample(src,24)
  for mode in ('carry','twin','one','copy','noise'):
   abc=list(string.ascii_letters);rng.shuffle(abc)
   enc={x:abc[j]+(abc[j+26]if mode=='twin'else '') for j,x in enumerate(string.ascii_lowercase)}
   def code(x):return ''.join(rng.choice(enc[c]) for c in x)
   inp=[];info=[]
   for j,(a,b,c) in enumerate(chosen):
    pos,tail,ctx=a;head='p'+tail;other=rng.choice(c)
    third=rng.choice([z for z in c if z[0].rsplit('.',1)[0]!=other[0].rsplit('.',1)[0]])
    x=b
    if mode=='one':x=(b[0]+'+'+third[0],tail,b[2][:1]+third[2][1:])
    if mode=='noise':x=third
    if mode=='copy':
     order=rng.sample(range(5),5);rnd=rng.sample(range(5),5)
     ctx=[ctx[z]for z in order]
     x=(b[0],tail,[b[2][z]for z in order])
     other=(other[0],tail,[other[2][z]for z in rnd])
    bit=rng.randint(0,1)
    pair=[x,other]if bit==0 else [other,x]
    pair[1]=(pair[1][0],rng.choice('kt')+tail,pair[1][2])
    cases0=[0,1];rng.shuffle(cases0)
    row=[[code(z)for z in [w]+following]for loc,w,following in [(pos,head,ctx)]+[pair[i]for i in cases0]]
    inp.append((str(j),row))
    info.append(dict(pair=tag,mode=mode,item=j+1,source=pos,bit=bit if mode!='noise' else '?',true='AB'[cases0.index(bit)] if mode!='noise' else '?',query=' '.join(row[0]),A=' '.join(row[1]),B=' '.join(row[2])))
   k,alg=add(inp,existing)
   for (_,row),t in zip(inp,info):
    q,x,y=rd.tails(row,alg.maps[k])
    t.update(pred=alg.choose(k,*row),local='A'if rd.score(q,x)>=rd.score(q,y)else'B')
   cases+=info
   stat=lambda z:sum(t['true']==t[z]for t in info)if mode!='noise' else ''
   res.append(dict(pair=tag,mode=mode,correct=stat('pred'),base=stat('local'),**alg.tests[k]))
 write(C/'transfer_input.tsv',cases);write(C/'transfer_sources.tsv',sources);write(C/'transfer_books.tsv',res)
 out=[]
 for m in ['carry','twin','one','copy','noise']:
  ls=[r for r in res if r['mode']==m]
  sums=lambda k:sum(r[k]for r in ls if r[k]!='') if ls[0][k]!='' else ''
  z=dict(mode=m,books=len(ls),items=24*len(ls),valid=sums('valid'),meaning=sums('meaning'),correct=sums('correct'),base=sums('base'))
  out.append(z)
  if m=='carry':out.append(dict(z,mode='same_marks_without_intent'))
 print(out);write(C/'transfer.tsv',out)
if __name__=='__main__':run()
