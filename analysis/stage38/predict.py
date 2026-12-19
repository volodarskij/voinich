from theme import *
import random,hashlib,sys
additional=sorted({t.p for t in read()if t.q not in 'ABCDEFG'and t.ill=='H' and t.kind.startswith('P')})
random.Random(382205).shuffle(additional)
zone={'f90r1':'2960,0,2340,3761','f90r2':'5300,0,2496,3761','f94v':'0,0,3050,3801','f95r1':'3050,0,2250,3801','f95r2':'5300,0,2342,3801'}
def process():
 pp=[];weights=[];extra=[];details=[]
 for i,p in enumerate(additional,1):
  extra.append(dict(id=f'X{i:02}',p=p,sheet=fol(p)['bifolio'],url=url(p,zone.get(p,'full'),'!440,520')))
 for ed,j,tag in [('ZL',False,'ZL'),('ZL',True,'join'),('IT',False,'IT')]:
  ls=sets(ed,j);m=defaultdict(set)
  for t in read(ed,j):
   if t.kind.startswith('P')and t.p in additional:m[t.p].update(x for x in t.words if x)
  for f in features0:
   y=labels(f,0)
   t=Trial(y,'sheet',2)
   w=Counter()
   for i,x in enumerate(ls):
    for k in sorted(x):w[k]+=t.train[0,i]/math.sqrt(len(x))
   weights.extend(dict(book=tag,f=f,token=k,weight=round(w[k],9),pages=' '.join(ids[i]for i,u in enumerate(ls)if k in u))for k in sorted(w))
   for z in extra:
    x=m[z['p']];s=sum(w[k]for k in sorted(x))/math.sqrt(len(x))
    pp.append(dict(book=tag,f=f,**{k:z[k]for k in ('id','p','sheet')},score=round(s,9),n=len(x)))
    if f=='heads':
     for k in sorted(x):
      if w[k]:details.append(dict(book=tag,id=z['id'],p=z['p'],token=k,weight=round(w[k]/math.sqrt(len(x)),10)))
 write(T/'key.tsv',extra);write(T/'forecast.tsv',pp);write(T/'weights.tsv',weights);write(T/'contribution.tsv',details)
def download():
 fetch([('theme/hold/'+t['id'],t['url'])for t in load(T/'key.tsv')],'theme/photos.tsv')
if __name__=='__main__':
 if '--download' in sys.argv:download()
 else:process()
