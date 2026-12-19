from cross import *
def compare(book):
 out=[]
 groups=defaultdict(dict)
 for row in load(W/(book+'-pages.tsv')):
  if row['shift']!='0':continue
  groups[row['role']][row['p']]=row
 for mask in ['all','common']:
  store=defaultdict(lambda:np.zeros((2,2)))
  common=groups['gap'].keys()&groups['wrap'].keys()
  for i,typ in enumerate(['gap','wrap']):
   for p,z in groups[typ].items():
    if mask=='common'and p not in common:continue
    store[z['q']][i]+=[int(z['n']),float(z['actual'])-float(z['expected'])]
  v=np.array(list(store.values()))
  def diff(a):
   raw=a[...,1]/a[...,0];return raw[...,0]-raw[...,1]
  rng=np.random.default_rng(35865)
  ids=rng.integers(len(v),size=(9999,len(v)))
  samples=v[ids].sum(axis=1)
  samples=samples[(samples[:,:,0]>0).all(axis=1)]
  u=v.sum(axis=0);lo,hi=np.quantile(diff(samples),[.025,.975])
  out.append(dict(book=book,selection=mask,common=len(common),q=len(v),gap=round(u[0,1]/u[0,0],6),wrap=round(u[1,1]/u[1,0],6),diff=round(diff(u),6),lo=round(lo,6),hi=round(hi,6)))
 return out
if __name__=='__main__':write(W/'direct.tsv',compare('ZL')+compare('IT'))
