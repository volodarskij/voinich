import json,csv,zipfile,re
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('../..')
prev=root/'stage38'
th=prev/'theme'
def rows(t):
 with open(t) as f:return list(csv.DictReader(f,delimiter='\t'))
ob=[{r['id']:r for r in rows(th/d/'labels.tsv')} for d in ['observer','second']]
ink=rows(prev/'ink/all.tsv')
x=np.load(prev/'ink/all.npz')['x']
assert len(x)==len(ink)
ix={}
for j,r in enumerate(ink):ix.setdefault((r['p'],r['g']),[]).append(j)
herb=json.load(open(root/'herbal_features.json'))
z=zipfile.ZipFile(root/'stage30/refs/explorer.zip')
data=[];avg=[]
for row in rows(th/'list.tsv'):
 p=row['p'];i=row['id'];f=json.loads(z.read('data/v1/folio/'+p+'.json'))
 if (f['hand'],f['language'],f['section'])!=('1','A','H'):continue
 fold=next(a for a,s in enumerate(('AB','CD','EFG')) if row['q'] in s)
 lab=[]
 for name in ['heads','blue','red','sides','root']:
  v=set(s[i][name] for s in ob)-{'?'}
  lab.append(int(v.pop()) if len(v)==1 else None)
 im=np.asarray(Image.open(th/'pics'/(i+'.jpg')).convert('RGB'),float)
 r,g,b=im.transpose(2,0,1)
 clr=[np.mean((b>g+6)&(b>r+15)),np.mean((r>g+40)&(r>b+32)),np.mean((g>r+10)&(g>b+10))]
 other=[herb[p][k] for k in ('flower_color','flower_shape','leaf_shape','root_type')]
 lines=[j for j,l in enumerate(f['lines']) if l[1]=='P']
 boxes=np.array([f['lines'][j][3] for j in lines if f['lines'][j][3]],float)
 boxes/=np.tile([f['width'],f['height']],2)
 x1,y1,x2,y2=boxes.T
 layout=[len(lines),sum(x2-x1),x1.min(),x2.max(),y1.min(),y2.max(),(x2-x1).std(),x1.std(),x2.std(),float(p.endswith('v'))]
 ins=[]
 for glyph in ['o','a','y','d','ch']:
  ids=ix.get((p,glyph),[])
  ins.append(x[ids].mean(0) if ids else np.full(x.shape[1],np.nan))
 avg.append(np.hstack(ins))
 def words(col):
  return [w[col] for w in f['words'] if w[1] in lines and re.fullmatch('[a-z]+',w[col] or '')]
 data.append(dict(**row,fold=fold,lab=lab,clr=clr,other=other,layout=layout,zl=words(3),it=words(4)))
print(len(data),min(len(d['zl']) for d in data),min(len(d['it']) for d in data),np.isnan(avg).mean())
assert len(data)==85
json.dump(data,open('features.json','w'))
np.savez_compressed('strokes',x=avg)
