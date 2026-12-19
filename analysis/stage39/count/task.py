import sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from source import *
C=B/'count';raw=load(C/'matched.tsv')
rng=random.Random(391289)
arr=[r for r in raw if r['ZL']!=r['IT']]
for t in ('dan','dain','daiin','daiiin'):
 arr+=rng.sample([r for r in raw if r['ZL']==r['IT']==t and r['tier']=='T1'],4)
rng.shuffle(arr)
mask=[dict(tag=f'V{i+1:02d}',**r)for i,r in enumerate(arr)]
write(C/'index.tsv',mask)
fetch([('count/tiles/'+r['tag'],r['url'].replace('/full/0/default.jpg','/490,/0/default.jpg'))for r in mask],'count/views.tsv')
