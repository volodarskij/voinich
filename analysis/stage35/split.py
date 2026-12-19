from pairs import *
def split():
 out=[]
 for book in FILES:
  rec=[r for r in corpus(book) if r.base=='da' and r.left]
  model=Fit([r for r in rec if not r.end and r.target in T],'L','group')
  by=defaultdict(lambda:defaultdict(list))
  for r in rec:
   if r.end:by[r.block,r.group,r.stratum][r.target].append(model.score(r,T))
  for t in ['iin','m']:
   for j,k in enumerate(T[1:],1):
    obs=[(q,b,wstat(a[0]-a[j]-d[0]+d[j]))for (q,b,s),v in by.items() for a,d in product(v[t],v[k])]
    out.append(dict(book=book,actual=t,other=k,**dict(zip('n bi q score lo hi'.split(),agg(obs)))))
 write(D/'split.tsv',out)
if __name__=='__main__':split()
