"""Assign four anonymous samples to two surfaces without a collation table."""
import argparse,csv,json
from pathlib import Path
from collections import defaultdict
from itertools import permutations
import numpy as np
from statistics import mean
D=Path(__file__).resolve().parent/'ink'
symbols=['o','a','d','y','ch']
def rows(path):
 with open(path,encoding='utf-8-sig')as f:return list(csv.DictReader(f,delimiter='\t'))
def cached():
 z=np.load(D/'all.npz')['x'][:,:78].astype(float)
 info=rows(D/'all.tsv')
 assert len(info)==len(z)
 out=defaultdict(list)
 for r,a in zip(info,z):out[r['p'],r['g']].append(a)
 return out
def custom(path):
 from measure import measure
 from PIL import Image
 out=defaultdict(list);files=defaultdict(list)
 for r in rows(path):
  if r['glyph']in symbols:files[path.parent/r['path']].append(r)
 for p,reg in files.items():
  with Image.open(p)as im:rgb=np.asarray(im.convert('RGB'))
  for r in reg:
   x,y,w,h=[int(r[k])for k in 'xywh']
   if x<0 or y<0 or w<=0 or h<=0 or x+w>rgb.shape[1]or y+h>rgb.shape[0]:raise ValueError(r)
   a=measure(rgb[y:y+h,x:x+w])
   if a is not None:out[r['id'],r['glyph']].append(a[:78].astype(float))
 return out
def rank(data,ids):
 ids=sorted(set(ids))
 if len(ids)!=4:raise ValueError('Нужны четыре различные выборки')
 gs=[g for g in symbols if all(data.get((p,g)) for p in ids)]
 if not gs:raise ValueError('Нет ни одного общего типа знака')
 av={(p,g):np.mean(data[p,g],axis=0)for p in ids for g in gs}
 def dis(a,b):return mean(float(np.sum((av[a,g]-av[b,g])**2))for g in gs)
 out=[]
 for p in ids[1:]:
  a=ids[0];b,c=[i for i in ids[1:]if i!=p]
  out.append(dict(pairs=[[a,p],[b,c]],cost=dis(a,p)+dis(b,c)))
 out.sort(key=lambda t:t['cost'])
 gap=out[1]['cost']-out[0]['cost']
 return dict(min_n={g:min(len(data[p,g])for p in ids)for g in gs},gap=gap,ambiguous=gap<1e-10,solutions=out)
def check():
 data=cached();items=[]
 for t in rows(D/'face.tsv'):
  if (t['set'],t['method'])!=('all','hinge'):continue
  ps=[t[k]+side for k in ('a','b')for side in ('r','v')]
  turns=[];ids=list('abcd')
  for order in permutations(ps):
   name=dict(zip(ids,order))
   result=rank({(i,g):data[name[i],g] for i in ids for g in symbols},ids)
   assert not result['ambiguous']
   for s in result['solutions']:
    pair=next([name[i] for i in a]for a in s['pairs']if ps[0]in [name[i] for i in a])
    s['class']='F'if ps[3]in pair else 'B'if ps[1]in pair else 'L'
   turns.append(result['solutions'][0]['class'])
  assert len(set(turns))==1
  cost={r['class']:r['cost']for r in result['solutions']}
  assert abs(float(t['dFB'])-cost['B']+cost['F'])<1e-10 and abs(float(t['dFL'])-cost['L']+cost['F'])<1e-10
  items.append(dict(sheet=t['sheet'],pages=' '.join(ps),choice=turns[0],margin=result['gap'],permutations=len(turns),least=min(result['min_n'].values())))
 assert len(items)==37 and sum(t['choice']=='F'for t in items)==28
 with open(D/'anonymous.tsv','w')as f:
  w=csv.DictWriter(f,fieldnames=items[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(items)
if __name__=='__main__':
 arg=argparse.ArgumentParser(description=__doc__)
 mode=arg.add_mutually_exclusive_group(required=True)
 mode.add_argument('--boxes',type=Path);mode.add_argument('--pages',nargs=4);mode.add_argument('--check',action='store_true')
 a=arg.parse_args()
 if a.check:check()
 else:
  data=custom(a.boxes)if a.boxes else cached()
  print(json.dumps(rank(data,a.pages or {p for p,g in data}),ensure_ascii=False,indent=2))
