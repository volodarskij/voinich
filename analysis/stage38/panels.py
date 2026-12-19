from source import *
import random,hashlib
ps=sorted({r.p for r in read()if r.q in'ABCDEFG' and r.ill=='H'})
random.Random(380715).shuffle(ps)
g=[dict(id=f'I{i:03}',p=p,q=fol(p)['quire'],sheet=fol(p)['bifolio'],url=url(p,w='!440,520'))for i,p in enumerate(ps,1)]
write(B/'theme/list.tsv',g)
def loadphoto(r):
 get(('theme/pics/'+r['id'],r['url']))
 return dict(**r,sha256=hashlib.sha256((B/'theme/pics'/(r['id']+'.jpg')).read_bytes()).hexdigest())
with concurrent.futures.ThreadPoolExecutor(3)as pool:write(B/'theme/scans.tsv',list(pool.map(loadphoto,g)))
