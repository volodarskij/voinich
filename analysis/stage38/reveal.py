from predict import *
from itertools import permutations
def reveal():
 truth={t['id']:t for t in load(T/'outside/labels.tsv')}
 forecast=load(T/'forecast.tsv');out=[];sample=[];sums=[]
 for book,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  m=defaultdict(set)
  for t in read(ed,j):
   if t.kind.startswith('P')and t.p in additional:m[t.p].update(x for x in t.words if x)
  for f in features0:
   a=[t for t in forecast if t['f']==f and t['book']==book]
   z=defaultdict(list)
   for t in a:
    truthy=truth[t['id']][f];w=m[t['p']];two=len({'dain','dal'}&w);four=two-len({'s','dam'}&w)
    obs=dict(**t,obs=truthy,two=two,four=four,visible=' '.join(sorted({'dain','dal','s','dam'}&w)))
    sample.append(obs)
    if truthy!='?':z[t['sheet']].append(obs)
   for model in (['score','two','four']if f=='heads'else['score']):
    rates=[];nx=0;ok=0;dist=np.array([0.])
    for sh,v in sorted(z.items()):
     actual=tuple(int(x['obs'])for x in v);est=[float(x[model])for x in v]
     def measure(y):
      return [vote((est[i]-est[j])*(y[i]-y[j]))for i,j in combinations(range(len(y)),2)if y[i]!=y[j]]
     comp=measure(actual)
     if not comp:continue
     r=mean(comp);ok+=sum(comp);nx+=len(comp);rates.append(r)
     choices=np.array([mean(measure(x))for x in sorted(set(permutations(actual)))])
     dist=(dist[:,None]+choices[None,:]).ravel()
     out.append(dict(book=book,feature=f,method=model,sh=sh,n=len(v),pairs=len(comp),wins=sum(comp),rate=round(r,6),ids=' '.join(x['id']for x in sorted(v,key=lambda x:float(x[model])))))
    if not rates:continue
    sums.append(dict(book=book,f=f,method=model,sheets=len(rates),pairs=nx,wins=ok,score=round(mean(rates),6),upper=int(np.sum(dist>=sum(rates)-1.e-9)),ways=len(dist),p=round(np.mean(dist>=sum(rates)-1.e-9),6)))
 write(T/'new.tsv',out);write(T/'reveal.tsv',sample);write(T/'test.tsv',sums)
def decompose():
 obs=labels('heads',0);t=Trial(obs,'sheet',4999)
 out=[];info=[]
 for book,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  ls=sets(ed,j);nom={k:defaultdict(set)for k in ['internal','start','last','notlast','strong','fixed','long','onlyambig']}
  for r in read(ed,j):
   if not r.kind.startswith('P')or r.p not in ids:continue
   for i,z in enumerate(r.words):
    if not z:continue
    for name,c in [('internal',0<i<len(r.words)-1),('start',i==0),('last',i==len(r.words)-1),('notlast',i<len(r.words)-1),('strong',r.cuts[i:i+1]!=[','] and (not i or r.cuts[i-1]!=',')),('fixed',','not in r.raw),('long',len(z)>=3),('onlyambig',','in r.raw)]:
     if c:nom[name][r.p].add(z)
  cases={k:[a[p]for p in ids]for k,a in nom.items()}
  codes={'dain','dal','dam','s'}
  for k,v in [('all',ls),('four',[r&codes for r in ls]),('no4',[r-codes for r in ls]),('no1',[{k for k in r if len(k)>1}for r in ls])]:
   cases[k]=v
  for k,o in cases.items():
   val,v=t.test(matrix(o),book=book,method=k);out.append(val)
   if k=='all':
    for sh in sorted(set(sheets)):
     ii=[i for i in range(n)if sheets[i]==sh and obs[i]>=0]
     comp=[vote((v[i]-v[j])*(obs[i]-obs[j]))for i,j in combinations(ii,2)if obs[i]!=obs[j]]
     if not comp:continue
     info.append(dict(book=book,sh=sh,pairs=len(comp),wins=sum(comp),score=round(mean(comp),6),obs=' '.join(ids[i]+'='+str(obs[i])for i in sorted(ii,key=lambda i:v[i]))))
  for q in sorted(set(qs)):
   y=obs.copy();y[np.array(qs)==q]=-1
   tr=Trial(y,'sheet',4999)
   row,_=tr.test(matrix(ls),book=book,method='without'+q)
   out.append(row)
 write(T/'checks.tsv',out);write(T/'parts.tsv',info)
if __name__=='__main__':reveal();decompose()
