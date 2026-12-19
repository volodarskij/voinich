from confirm import *
from realign import getset
getset()
fixed=[r for r in load(T/'fields.tsv') if r['IT']==r['ZL']]
pages=Counter(r['p'] for r in fixed)
new=load(T/'IT/list.tsv')
def generator(data,folder):
 for r in data:
    im=Image.open(folder/(r['card']+'.jpg'))
    yield r['p'],r['q'],r['card'],r['g'],np.array(im.convert('L'),dtype=float)
rows=[]
for mode,items,folder in [('stable',[r for r in fixed if pages[r['p']]==2],T/'other'),('protocol',new,T/'IT/other')]:
 r=list(records(generator(items,folder)))
 write(T/'IT'/(mode+'.tsv'),r)
 for q in ['all','T','notT']:
    vals=[d for d in r if q=='all' or d['q']==q or q=='notT' and d['q']!='T']
    rows.append(dict(mode=mode,q=q,**summary(vals)))
write(T/'IT/summary.tsv',rows)
print('original cards agreeing',len(fixed),'new data',len(new),'overlap',sum(r['previous']!='-' for r in new))
