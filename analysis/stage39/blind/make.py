from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'history'))
from corpus import *
import numpy as np
rng=np.random.default_rng(390147)
def fake(mode):
 w=np.arange(1,801)**(-.994)
 mat=rng.choice(len(w),(24,20,8),p=w/w.sum())+1
 u=int(rng.integers(30,151));side=int(rng.choice([-1,1]))
 key=[1,2,3,4]
 if mode=='perm':
  key=list(map(int,rng.permutation(key)))
 target={}
 pos=sorted(rng.choice(480,int(rng.integers(90,121)),replace=False))
 prev=3
 for at in pos:
  p,l=map(int,divmod(at,20))
  j=int(rng.integers(8))
  obs=int(rng.choice([1,2,3,4],p=[.02,.27,.68,.03]))if rng.random()>.15 else prev
  prev=obs
  mat[p,l,j]=-obs
  hit=0<=j+side<8 and rng.random()<(.07 if mode=='weak'else 0 if mode=='blank'else .32)
  if hit:
   mat[p,l,j+side]=u
   if mode in ('direct','perm','weak'):target[f'{p+1}.{l+1}.{j+1}']=key[obs-1]
 rows=[(p,l,[str(int(x)) for x in line]) for p,page in enumerate(mat) for l,line in enumerate(page)]
 return rows,{str(-i):i for i in range(1,5)},dict(mode=mode,key=key,unit=str(u),side=side,target=target)
def make():
 entries=[fake(mode)for mode in ('direct','perm','weak','ornament','blank')for i in range(12)]
 for id in PILOT:
  entries.append((list(tei(id)),NUM,dict(mode=id)))
 for q in ['M','T','']:
  entries.append((list(ms(only=q)),fam(),dict(mode='ZL'+q)))
 answers={};corpus={}
 for i,k in enumerate(rng.permutation(len(entries))):
  name='B%03d'%(i+1)
  rows,key,ans=entries[k]
  tokens=sorted(set(w for p,l,row in rows for w in row if w and w not in key)|({ans['unit']}if 'unit'in ans else set()))
  code={w:'x'+str(x) for w,x in zip(tokens,rng.permutation(len(tokens)))}
  code.update({w:'z'+str(v)for w,v in key.items()});code['']='?'
  doc=[]
  for p,l,row in rows:
   if not doc or p!=p0:doc.append([])
   doc[-1].append(' '.join(code[w] for w in row));p0=p
  if 'unit'in ans:ans['unit']=code[ans['unit']]
  else:ans['decoded']={v:w for w,v in code.items()}
  answers[name]=ans;corpus[name]=doc
 for name,obj in [('pages',corpus),('truth',answers)]:
  (Path(__file__).resolve().parent/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':make()
