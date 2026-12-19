"""Exploratory positive control. Identify a second Yale delivery of the
same location among other T1 examples of the same sign on that side."""
from measure import *
from score import values,dst,med,tol,rounded
def audit():
 rows=load(base/'measures.tsv')
 imgs=load(base/'audit.tsv')
 out=[]
 for img in imgs:
  key=img['file'].removesuffix('.jpg')
  pg=key.split('.')[0]
  ch='sh' if pg=='f104r' else 'n'
  pool=[r for r in rows if r['ch']==ch and r['page']==pg and r['mode']=='standard']
  t=next(r for r in pool if r['word']==key)
  x0,y0=map(int,img['url'].split('/')[-4].split(',')[:2])
  a,b,c,d=map(int,t['box'].split(','))
  rgb=np.asarray(Image.open(base/'cache'/img['file']))[b-y0:d-y0,a-x0:c-x0].astype(float)
  lum=.299*rgb[:,:,0]+.587*rgb[:,:,1]+.114*rgb[:,:,2]
  x=np.array(values(stats(lum,.4)))
  ctrl=np.array([values(r) for r in pool])
  ii,jj=np.triu_indices(len(ctrl),1)
  scale=tol(med(dst(ctrl[ii],ctrl[jj])))
  dists=(dst(x,ctrl)/scale).mean(axis=-1)
  idx=pool.index(t)
  out.append(dict(word=key,ch=ch,n=len(pool),rank=int(np.sum(dists<=dists[idx])),distance=rounded(dists[idx]),nearest_other=rounded(np.min(np.delete(dists,idx))),region_sha256=img['sha256']))
 write(base/'audit_rank.tsv',out)
if __name__=='__main__':audit()
