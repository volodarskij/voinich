from iv import *
import csv,collections
def tsv(k):
 with open(B/(k+'.tsv')) as f:return list(csv.DictReader(f,delimiter='\t'))
a=tsv('width/sites')
assert len(a)==len({r['id'] for r in a}) and sum(r['gap']=='1' for r in a)==678
d={r['id']:r for r in a}
for scope,n in [('same',49),('broad',81)]:
 m=[r for r in tsv('width/matches') if r['series']==scope]
 assert len(m)==len({r['gap'] for r in m})==len({r['dot'] for r in m})==n
 for r in m:
  x=d[r['gap']];y=d[r['dot']]
  assert x['gap']=='1' and y['gap']=='0' and x['both']==y['both']=='1'
  assert x['q']==y['q'] and (scope=='broad' or x['page']==y['page'])
  for k,lim in [('width',1.2),('px',1.35)]:assert 1/lim-1e-8<=float(x[k])/float(y[k])<=lim+1e-8
allg=[(r,i,w) for r in read('ZL',True) if r.kind=='P0' for i,w in enumerate(r.words) if i and r.cuts[i-1]=='<->' and w]
assert len(allg)==723
family=[(r.name,w) for r,i,w in allg if re.match('^[oy][kt]',w)]
assert len(family)==197
z=tsv('physical/verified')
assert len(z)==280
assert not collections.Counter((r['id'].rsplit('.w',1)[0],r['word']) for r in z if r['gap']=='1')-collections.Counter(family)
for r in z:
 assert float(r['shade'])>=0
 if r['pair']:
  p=d[r['pair']];t=d[r['id']]
  assert p['page']==t['page'] and p['right'][:2]==t['right'][:2] and p['gap']!=t['gap']
test=[r for r in z if r['q']!='A' and r['usable']=='1' and r['gap']=='1']
assert len(test)==148 and sum(r['joint']=='B' for r in test)==113
assert sum(float(r['shade'])<1 for r in test)==47
dists=tsv('column/dist');assert len(dists)==6*34*15
assert {r['column'] for r in dists if r['rank']=='1' and r['slot']=='17'}=={'38'}
col=[]
for book in ['ZL','IT']:
 v={r.line:r.raw for r in read(book) if r.p=='f66r' and 16<=r.line<=49}
 col.append(v)
 print('duplicate 17',book,[i for i in range(16,33) if v[i]==v[i+17]])
def agree(i):return col[0][i]==col[1][i] and re.fullmatch('[a-z]+',col[0][i])
valid=[i for i in range(16,33) if agree(i) and agree(i+17)]
print('stable',len(valid),'equal',sum(col[0][i]==col[0][i+17] for i in valid))
assert len(valid)==13
print('images',len(list(B.rglob('*.jpg'))),'all invariants verified')
