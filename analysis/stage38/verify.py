from source import *
from read_ink import cached,custom,rank
from hashlib import sha256
import sys
import numpy as np
def check(file,**attrs):
 [r]=[t for t in load(B/file) if all(t[k]==str(v)for k,v in attrs.items())]
 return r
def checksum(p,v):assert sha256(p.read_bytes()).hexdigest()==v,p
def run():
 from series import rows as series
 assert [t[-1] for t in series(['dan dain daiin daiiin'])]==[1,2,3,4]
 assert check('theme/third.tsv',book='ZL')['upper']=='21'
 assert check('theme/choice.tsv',book='IT',next_a=0,plus='dain dal',minus='dam')['observed']=='0.756349'
 for v,n,h in [('fresh',77,13),('exact',65,17)]:
  scores=check('numbers/results.tsv',book='ZL',classes=v,kind='da',method='first',plus='1')
  assert int(scores['covered'])==n and float(scores['hit'])==h
 assert check('numbers/ordinal/summary.tsv',mode='main')['cycle']=='133'
 assert len(load(B/'numbers/minims/matched.tsv'))==946
 assert len(load(B/'numbers/minims/disagreements.tsv'))==12
 for kind,n in [('link',4),('unit',12)]:
  row=check('numbers/generalize.tsv',book='ZL',region='rest',stem='other',kind=kind,first='2')
  assert int(row['n'])==n and int(row['hits'])==0
 for p in ['all','extra','pilot']:
  r=load(B/'ink'/(p+'.tsv'));x=np.load(B/'ink'/(p+'.npz'))['x']
  assert x.shape==(len(r),130)and np.isfinite(x).all()
  assert np.allclose((x[:,:78]**2).sum(axis=1),1)
 for t in load(B/'theme/scans.tsv'):checksum(B/'theme/pics'/(t['id']+'.jpg'),t['sha256'])
 assert len(load(B/'ink/pairs.tsv'))==192
 assert check('ink/summary.tsv',method='hinge',zone='main')['upper']=='265'
 assert sum(int(x['correct'])for x in load(B/'ink/assignment.tsv')if x['method']=='hinge')==28
 a=check('ink/side.tsv',method='hinge',subset='original')
 assert [int(a[k])for k in ('n','face','binding','position')]==[37,28,6,3]
 assert check('audit/summary.tsv',method='residual',subset='all')['face']=='19'
 assert check('theme/agreement.tsv',f='heads')['same']=='103'
 assert check('theme/fine.tsv',mode='sheet',edition='ZL')['upper']=='1800'
 assert check('theme/test.tsv',book='ZL',method='score',f='heads')['wins']=='5'
 assert check('theme/test.tsv',book='ZL',method='four',f='heads')['upper']=='3'
 t=check('theme/cross.tsv',book='ZL',drop='none',group='all')
 assert t['score']==check('theme/hands.tsv',mode='sheet',learn='otherAB',book='ZL',group='all')['score']
 assert t['b_tail']=='10' and t['q_tail']=='4'
 assert check('blind/grades.tsv',method='solo',mode='real')['bits']=='0.0'
 assert check('blind/fresh/summary.tsv',mode='style')['code']=='30'
 assert check('blind/fresh/summary.tsv',mode='order')['informed_hits']=='570'
 sel={'f18r':'K','f18v':'L','f23r':'J','f23v':'I'}
 example=[dict(id=sel[t['p']],path='../cache/'+t['p']+'.jpg',glyph=t['g'],**{k:t[k]for k in 'xywh'})for t in load(B/'ink/all.tsv')if t['p']in sel]
 path=B/'ink/example.tsv';write(path,example)
 z=cached();v=rank(z,sel)
 if '--images'in sys.argv:
  for t in load(B/'originals.tsv'):checksum(B/'cache'/(t['p']+'.jpg'),t['sha256'])
  for t in load(B/'extra.tsv'):
   for p in t['panels'].split():checksum(B/'cache'/(p+'.jpg'),t['sha256'])
  result=rank(custom(path),sel.values())
  assert abs(v['gap']-result['gap'])<1e-10
  assert [set(a)for a in result['solutions'][0]['pairs']]==[{'K','I'},{'L','J'}]
 print('Stage 38 integrity and numerical controls passed')
if __name__=='__main__':run()
