import numpy as np,zipfile,json,csv
def read(s):return csv.DictReader(open('../residual/'+s+'.tsv'),delimiter='\t')
m={r['line']:r for r in read('meta')}
a=np.load('../states/lines.npz')
sym={c:i for i,c in enumerate(a['signs'])}
z=zipfile.ZipFile('../stage30/refs/explorer.zip')
d={}
for p in ['f113r','f113v','f114r','f114v']:
 f=json.loads(z.read('data/v1/folio/'+p+'.json'))
 for l in f['lines']:
  k=l[0];r=m.get(k,{})
  d[k]=dict(x=[],w=[],e={},star=int(r.get('fill',-1)) if r.get('star')=='1' else -1,near=int(r.get('nearFill',-1)) if r.get('near')=='1' else -1,extra=k not in m)
 for i,c,b,t,*_ in f['glyphs']:
  r=d[f['lines'][f['words'][i][1]][0]]
  r['x'].append(sym.get(c,1) if t=='T1' else 1);r['w'].append(i)
for k,r in m.items():
 i=int(r['id']);assert d[k]['x']==list(a['X'][i,:a['lens'][i]]),k
for r in read('residuals'):d[r['line']]['e'][int(r['position'])-1]=float(r['residual'])
json.dump([list(a['signs']),d],open('lines.json','w'))
np.savez('model',**{k:np.stack([np.load('../states/h64_%d_2.npz'%s)[k] for s in (17,71)]) for k in ['pi','A','B']})
for t in ['star','near']:print([sum(v[t]>=0 for k,v in d.items() if k.startswith(p)) for p in ['f113r','f113v','f114r','f114v']])
