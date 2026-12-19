from measure import *
import os
def extra():
 panels=sorted({r.p for r in read() if r.q in 'OQS' and r.kind.startswith('P')})
 keys={}
 for p in panels:keys.setdefault(url(p),[]).append(p)
 def check(k):
  ps=keys[k];p=ps[0];get(('cache/'+p,k))
  first=B/'cache'/(p+'.jpg')
  with Image.open(first)as im:
   assert im.size==(fol(p)['width'],fol(p)['height']);im.verify()
  for oth in ps[1:]:
   path=B/'cache'/(oth+'.jpg')
   if not path.exists():os.link(first,path)
   assert path.read_bytes()==first.read_bytes()
  return dict(page=p,panels=' '.join(ps),url=k,sha256=hashlib.sha256(first.read_bytes()).hexdigest())
 with concurrent.futures.ThreadPoolExecutor(4)as pool:write(B/'extra.tsv',list(pool.map(check,keys)))
 res=[collect(p)for p in panels]
 out=sum((t for t,x in res),[]);x=np.concatenate([a for t,a in res])
 write(D/'extra.tsv',out);np.savez_compressed(D/'extra.npz',x=x)
if __name__=='__main__':extra()
