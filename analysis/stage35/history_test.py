from make import *
from extract import H
forms=['de','eine','aine']
def tests():
 tokens=[t for t in german() if t.target[:-1] in forms and t.target[-1] in 'mn']
 scores=[];pred=[];pairdetail=[]
 for side in ['L','R','LR']:
  model=Fit([t for t in tokens if not t.short and not t.end],side,'group')
  for short in [1,0]:
   for end in [0,1]:
    obs=[]
    for base in forms:
     opt=[base+'m',base+'n'];groups=defaultdict(lambda:[[],[]])
     for x in tokens:
      if x.short!=short or x.end!=end or x.target not in opt or (short and x.base!=base+'̅'):continue
      v=model.score(x,opt)
      if v is None:continue
      z=v[0]-v[1]
      groups[x.group][opt.index(x.target)].append((z,x))
      pred.append(dict(side=side,id=x.id,base=base,written=x.base,truth=x.target,end=x.end,short=short,left=x.left,right=x.right,log2m_n=round(z,4),guess=opt[int(z<0)] if z else '-'))
     vs=[]
     for g,(a,b) in groups.items():
      if not a or not b:continue
      aa=np.array([v for v,x in a]);bb=np.array([v for v,x in b])
      r=np.subtract.outer(aa,bb).flatten()
      value=np.mean((r>1.e-10)+.5*(np.abs(r)<=1.e-10))
      if short and end:
       for (va,x),(vb,y) in product(a,b):
        pairdetail.append(dict(side=side,base=base,book=g,a=x.id,b=y.id,delta=round(va-vb,5),credit=wstat(va-vb)))
      vs.extend([(g,g,value)]*len(r))
     obs+=vs
     tab=dict(short=short,end=end,side=side)
     scores.append(dict(**tab,base=base,**dict(zip('pairs books nblock acc lo hi'.split(),agg(vs)))))
    scores.append(dict(**tab,base='total',**dict(zip('pairs books nblock acc lo hi'.split(),agg(obs)))))
 write(H/'scores.tsv',scores)
 write(H/'detail.tsv',pred);write(H/'matched.tsv',pairdetail)
if __name__=='__main__':tests()
