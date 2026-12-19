"""python3 query.py 'otcheo_aiin' --book ZL"""
import argparse,csv,math
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
def read(path):
 with path.open() as f:yield from csv.DictReader(f,delimiter='\t')
def keys(u,v):
 a='^'+u;b=v+'$';pos=(min(4,len(u)),min(4,len(v)))
 return [0,pos,a[-1],b[0],a[-2:],b[:2],a[-3:],b[:3],(a[-1],b[0]),(a[-2:],b[:2]),(a[-3:],b[:3]),(a,b),(a[-3:],b[0]),(a[-1],b[:3]),(pos,a[-1],b[0])]
def predict(mask,book):
 u,v=mask.split('_')
 w=next(r for r in read(P/'weights.tsv') if r['book']==book and r['task']=='char' and r['model']=='word')
 target=keys(u,v);counts=[Counter() for _ in target];abc=set()
 for r in read(P/(book+'-words.tsv')):
  t=r['word'];abc.update(t)
  for i,c in enumerate(t):
   for j,val in enumerate(keys(t[:i],t[i+1:])):
    if val==target[j]:counts[j][c]+=int(r['count'])
 s={c:sum(float(w['w'+str(j)])*math.log(.35+a[c]) for j,a in enumerate(counts)) for c in sorted(abc)}
 e={c:math.exp(t-max(s.values())) for c,t in s.items()}
 return [(u+c+v,e[c]/sum(e.values())) for c in sorted(e,key=e.get,reverse=True)]
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mask');p.add_argument('--book',choices=['ZL','IT'],default='ZL');a=p.parse_args()
 if a.mask.count('_')!=1:p.error('Один пропуск _')
 for word,prob in predict(a.mask,a.book)[:5]:print(word,format(prob,'.3%'))
