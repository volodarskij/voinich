from pairs import *
from control.reader.read import evaluate
def strict():
 out=[];rng=np.random.default_rng(35810)
 for book in FILES:
  rec=[r for r in corpus(book) if r.base=='da' and r.left and r.right]
  ids=sorted(set(r.group for r in rec))
  for j in range(50):
   train=set(rng.choice(ids,len(ids)//2,replace=False))
   for half in (0,1):
    train=set(ids)-train
    tr=[(r.left,r.right,'da'+r.target,'-') for r in rec if r.group in train and not r.end and r.target in T]
    for k in ['m','iin','in','l','r']:
     test=[(r.left,r.right,'?','A') for r in rec if r.group not in train and r.end and r.target==k]
     if not test:continue
     batch='trial'
     d=evaluate(batch,tr,test)
     out.append(dict(book=book,step=j,half=half,truth=k,n=len(test),guess=d[2],forced=d[3],conf=d[4],training=' '.join(sorted(train))))
 write(B/'control/strict.tsv',out)
 summary=[]
 for book in FILES:
  for k in ['m','iin','in','l','r']:
   rows=[a for a in out if a['book']==book and a['truth']==k]
   yes=Counter(a['guess']for a in rows)
   best=Counter(a['forced']for a in rows)
   summary.append(dict(book=book,truth=k,total=len(rows),median=np.median([a['n']for a in rows]),reject=yes['-'],**{'call_'+t:yes['da'+t]for t in T},**{'best_'+t:best['da'+t]for t in T}))
 write(B/'control/strict_stats.tsv',summary)
if __name__=='__main__':strict()
