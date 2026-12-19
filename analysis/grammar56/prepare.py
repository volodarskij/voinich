import json,zipfile,collections
abc,d=json.load(open('../records56/lines.json'))
def words(x,w):
 a={}
 for c,i in zip(x,w):a[i]=a.get(i,'')+c
 return list(a.values())
train=[{k:words([abc[i] for i in d[k]['x']],d[k]['w']) for k in r['lines']} for r in json.load(open('../records56/records.json'))]
test=[]
z=zipfile.ZipFile('../stage30/refs/explorer.zip')
for i in range(103,116):
 if i in (113,114):continue
 for side in 'rv':
  key='data/v1/folio/f%d%s.json'%(i,side)
  if key not in z.namelist():continue
  f=json.loads(z.read(key));groups={}
  for j,(k,_,p,*_) in enumerate(f['lines']):
   g=[(c if t=='T1' and c in abc else '?',w) for w,c,b,t,*_ in f['glyphs'] if f['words'][w][1]==j]
   assert g
   groups.setdefault(p,{})[k]=words(*zip(*g))
  test.extend(groups.values())
json.dump([train,test],open('data.json','w'))
for a in train,test:
 print(len(a),sum(map(len,a)),collections.Counter(map(len,a)),sum(len(l) for r in a for l in r.values()))
