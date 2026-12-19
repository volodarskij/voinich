from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from source import *
pages,truth,pred=[json.loads((D/(name+'.json')).read_text())for name in ['pages','truth','pred']]
assert pages.keys()==truth.keys()==pred.keys() and len(pred)==66
stats=defaultdict(Counter);controls=[];tokens=[];summ=[]
for id,b in pages.items():
 t,p=truth[id],pred[id]
 assert 0<=p['prob']<=1 and p['side']in (-1,1)and sorted(p['key'])==list(range(1,5))
 use=p['prob']>=.5;found={}
 for l,page in enumerate(b,1):
  for n,row in enumerate(page,1):
   words=row.split()
   for j,w in enumerate(words):
    if not w.startswith('z'):continue
    k=j+p['side']
    if 0<=k<len(words)and words[k]==p['unit']:found[f'{l}.{n}.{j+1}']=p['key'][int(w[1:])-1]
 if 'decoded'in t:
  controls.append(dict(book=id,source=t['mode'],unit=t['decoded'][p['unit']],side=p['side'],n=len(found),prob=p['prob'],accept=int(use)))
  continue
 if not use:found={}
 labels=t['target']
 for k in sorted(set(labels)|set(found)):tokens.append(dict(book=id,mode=t['mode'],location=k,correct=labels.get(k,''),prediction=found.get(k,'')))
 info=dict(books=1,read=int(use),correct_neighbor=int(t['mode']!='blank'and use and (t['unit'],t['side'])==(p['unit'],p['side'])),full_key=int(bool(labels)and t['key']==p['key']),n=len(labels),calls=len(found),located=len(set(labels)&set(found)),exact=sum(labels[k]==v for k,v in found.items()if k in labels))
 stats[t['mode']].update(info)
 summ.append(dict(book=id,mode=t['mode'],key=','.join(map(str,t['key']))if labels else '-',obs=','.join(map(str,p['key'])),**info))
write(D/'metrics.tsv',[dict(mode=m,**s)for m,s in sorted(stats.items())])
write(D/'controls.tsv',controls);write(D/'tokens.tsv',tokens);write(D/'individual.tsv',summ)
