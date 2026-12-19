from notch import *
def summary(z):
 c=Counter((r['g'],'a' if float(r['median'])>=.06 else 'o') for r in z)
 groups=defaultdict(dict)
 for r in z:groups[r['p']][r['g']]=r['median']
 pairs=[int(j['a']>j['o'])-int(j['o']>j['a']) for j in groups.values()]
 return dict(n=len(groups),aa=c['a','a'],oo=c['o','o'],balance=round((c['a','a']+c['o','o'])/len(z),4),gt=pairs.count(1),eq=pairs.count(0),lt=pairs.count(-1))
def run():
 rows=list(records(examples(True)))
 write(T/'held.tsv',rows)
 grouped=[dict(q=q,**summary([r for r in rows if q==r['q'] or (q=='notT' and r['q']!='T') or q=='all'])) for q in ['all','notT']+sorted(set(r['q'] for r in rows))]
 write(T/'score.tsv',grouped)
 L=[]
 for n in range(24,49):
  for i,(x,y) in enumerate([(2561,1366),(2649,1358)]):
   v=[scores(band('116v',b,(x-n,y-n,x+n,y+n)))[0] for b in bands]
   L.append(dict(w=n*2,place=i+1,**dict(zip(['b%d'%b for b in bands],v)),a=sum(z>=.06 for z in v)))
 write(T/'size.tsv',L)
if __name__=='__main__':run()
