from blind.solver import run
import json,csv,numpy as np
D=sorted(json.load(open('images/features.json')),key=lambda d:d['fold'])
rng=np.random.default_rng(42)
rows=[['trait','train','test','yes','train_majority_hits','linked','hits','expected','p','p5']]
out=[['trait','p','sheet','true','forecast']]
for j,trait in enumerate(['heads2','blue','red','sides','root']):
 docs=[];truth=[];sheets=[];ids=[]
 for d in D:
  if d['lab'][j]==None:continue
  y=int(d['lab'][j]>=(1 if j else 2))
  if d['fold']==2:truth.append(y);sheets.append(d['sheet']);ids.append(d['p']);y=None
  docs.append(dict(p=d['p'],words=d['zl'],y=y))
 v,info=run(dict(id=trait,pages=docs))
 a=np.array(truth);b=np.array(v['bits']);train=[d['y'] for d in docs if d['y']!=None]
 m=int(sum(train)>len(train)/2)
 # Exact null by convolution of match counts within each held-out bifolio
 import itertools
 prob=np.array([1.])
 for sheet in sorted(set(sheets)):
  where=np.array(sheets)==sheet
  h=np.bincount([sum(np.array(t)==b[where]) for t in itertools.permutations(a[where])],minlength=where.sum()+1)
  prob=np.convolve(prob,h/h.sum())
 hits=sum(a==b);p=prob[hits:].sum()
 rows.append([trait,len(train),len(a),sum(a),sum(a==m),int(v['linked']),hits,prob@np.arange(len(prob)),p,min(p*5,1)])
 out.extend([trait,*r] for r in zip(ids,sheets,a,b))
for name,r in [('transfer',rows),('transfer_preds',out)]:
 with open(name+'.tsv','w') as f:csv.writer(f,delimiter='\t').writerows(r)
