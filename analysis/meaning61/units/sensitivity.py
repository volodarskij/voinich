# Diagnostic after reviewing the page-stratified test. No independent confirmation.
import csv, collections, numpy as np
rng=np.random.default_rng(193)
with open('slots.tsv') as f:allrows=list(csv.DictReader(f,delimiter='\t'))
with open('sensitivity.tsv','w') as output:
 w=csv.writer(output,delimiter='\t');w.writerow('source check strata n informativeStrata observed expected pPage pFolioSign'.split())
 for src in ('T1','ZL'):
  r=[d for d in allrows if d['source']==src and d['prefix']=='qo' and d['suffix'] in ['aiin','edy']]
  for name in ('full','lineDedup','pos','leaveM','leaveT','onlyM','onlyT'):
   m=collections.defaultdict(lambda:[0]*4);seen=set()
   for d in r:
    if name.startswith('leave') and d['quire']==name[-1]:continue
    if name.startswith('only') and d['quire']!=name[-1]:continue
    page,line=d['word'].split('.')[:2]
    term=(page,line,d['suffix'],d['middle'])
    if name=='lineDedup' and term in seen:continue
    seen.add(term)
    m[(page,d['pos'] if name=='pos' else '')][int(d['suffix']=='edy')*2+int(d['middle']=='t')]+=1
   h=collections.Counter();n=obs=ex=count=0;sim=np.zeros(19999)
   for (page,_),(ka,ta,ke,te) in sorted(m.items()):
    e=(ka+ke)*(ke+te)/(ka+ta+ke+te)
    n+=ka+ta+ke+te;obs+=ke;ex+=e
    if min(ka+ke,ta+te,ka+ta,ke+te)>0:
     sim+=rng.hypergeometric(ka+ke,ta+te,ke+te,len(sim))
     count+=1;h[page.split('r')[0].split('v')[0]]+=ke-e
    else:sim+=ke
   fs=rng.choice([-1,1],size=(len(sim),len(h)))@np.array(list(h.values()))
   def p(a):return (1+int((abs(a)>=abs(obs-ex)-1e-10).sum()))/(1+len(a))
   w.writerow([src,name,len(m),n,count,obs,ex,p(sim-ex),p(fs)])
