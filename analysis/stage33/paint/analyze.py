from pathlib import Path
import numpy as np
from PIL import Image
from collections import defaultdict,Counter
from functools import lru_cache
import csv
from hashlib import sha256
P=Path(__file__).resolve().parent
links={r['file'].split('.')[0]:r for r in csv.DictReader((P/'tiles.tsv').open(),delimiter='\t')}
@lru_cache(maxsize=None)
def pixels(name):
 f=P/links[name]['file']
 assert sha256(f.read_bytes()).hexdigest()==links[name]['sha256']
 return np.asarray(Image.open(f))
rows=[s.split() for s in (P/'sample.txt').read_text().splitlines() if not s.startswith('#')]
def measure(n,t,points=rows):
 out=[]; by=defaultdict(list)
 for g,lab,name,x,y in points:
  x=int(x);y=int(y)
  pixels0=pixels(name)[y-n:y+n+1,x-n:x+n+1]
  assert pixels0.shape==(2*n+1,2*n+1,3)
  R,G,B=map(int,np.median(pixels0,axis=(0,1)))
  code='R' if R-G>=t and 4*(R-G)>5*(G-B) else 'G' if G-R>=10 and G-B>=5 else 'B' if B-G>=5 and B-R>=10 else 'O'
  by[g].append(code)
  out.append([g,lab,name,x,y,R,G,B,R-G,code])
 return out,by
def table(f,header,rows):
 with (P/f).open('w') as h:
  w=csv.writer(h,delimiter='\t',lineterminator='\n')
  w.writerow(header.split()); w.writerows(rows)
table('samples.tsv','group label file x y R G B red_minus_green class',measure(10,40)[0])
# Test one decoded target per page. Additional groups are sensitivity cases.
groups={'leaf':'G','stem':'R','fork':'R','stripe':'R','petal_r':'R','outside':'G',
        'branch':'R','root4':'R','floret_v':'R','petal_p':'B','petal_por':'B','floret_p':'B'}
def evaluate(n,t):
 vals,by=measure(n,t)
 data=defaultdict(list)
 for row in vals:data[row[0]].append(row[-2])
 def score(g):
  pred=groups[g]
  c,*controls=by[g]
  obs=int(c==pred)
  freq=sum(x==pred for x in controls)/len(controls)
  matched=.5 if freq==.5 else int((freq>.5)==obs)
  avg=sum(int((a==pred)==obs) for a in controls)/len(controls)
  return [g,pred,c,','.join(controls),obs,matched,round(avg,4)]
 def ev(label,keys):
  s=[score(k) for k in keys]
  return [2*n+1,t,label,len(s),sum(r[-3] for r in s),sum(r[-2] for r in s),round(sum(r[-1] for r in s),3)]
 def mae(keys):
  err1=[];err2=[]
  for k in keys:
   obs=data[k][0]
   err1.append(abs(obs-np.median([data[m][0] for m in keys if m!=k])))
   err2.append(abs(obs-np.median(data[k][1:])))
  return [2*n+1,','.join(keys),np.mean(err1),np.mean(err2)]
 s=[ev("rot",['stem','fork']),ev('red4',['stem','fork','stripe','petal_r']),
    ev('core5',list(groups)[:5]),ev('fixed3',['leaf','stem','stripe']),
    ev('rmax8',[*list(groups)[:5],'branch','root4','floret_v']),
    ev('blue2',['petal_p','floret_p'])]
 return [score(k) for k in groups],s,[mae(['stem','fork','stripe','petal_r']),mae(['stem','fork','stripe'])]
table('predictions.tsv','site cue observed controls hit_cue hit_majority mean_hit_random_control',evaluate(10,40)[0])
table('sensitivity.tsv','window threshold test n hit_cue hit_majority sum_hit_random_control',
 [r for n in (7,10,14) for t in (35,40,45,50) for r in evaluate(n,t)[1]])
table('mae.tsv','window sites error_r_family error_same_detail',
 [r for n in (7,10,14) for r in evaluate(n,40)[2]])
otherrows=[]
for s in (P/'others.txt').read_text().splitlines():
 if s.startswith('#'):continue
 page,*vals=s.split()
 for j,typ in enumerate(('stem','root','leaf')):
  otherrows.append((typ,page,page+'_other',*vals[2*j:2*j+2]))
table('others.tsv','type page file x y R G B red_minus_green class',measure(2,40,otherrows)[0])
comp=[]
for n in [1,2,3]:
 for t in [35,40,45,50]:
  meas,d=measure(n,t,otherrows)
  for typ,cue in zip(('stem','root','leaf'),'RRG'):
   comp.append((2*n+1,t,typ,cue,len(d[typ]),d[typ].count(cue),np.median([r[-2] for r in meas if r[0]==typ])))
table('others_sensitivity.tsv','window threshold type cue n matches median_R_minus_G',comp)
from itertools import permutations
# Assign four prompts to distinct control pages, preserving detail type.
main=measure(10,40)[0]
others,db=measure(2,40,otherrows)
hx=Counter(int(db['leaf'][a]=='G')+int(db['stem'][b]=='R')+int(db['root'][c]=='R')+int(db['root'][d]=='R') for a,b,c,d in permutations(range(10),4))
table('counterfactual.tsv','hits arrangements total fraction',[(k,hx[k],sum(hx.values()),hx[k]/sum(hx.values())) for k in range(5)])
comparisons=[]
for site,typ,cue in [('leaf','leaf','G'),('stem','stem','R'),('fork','root','R'),('stripe','root','R')]:
 r=next(r for r in main if r[0]==site)
 obs=int(r[-1]==cue)
 typ_pred=int(db[typ].count(cue)>5)
 comparisons.append([site,typ,cue,obs,db[typ].count(cue),typ_pred,int(obs==typ_pred),obs])
table('independent.tsv','site type cue observed_match n_match_control predicted_match_by_type correct_by_type correct_by_cue',comparisons)
print('Из 4 случаев — по пометке, по типу, доля перестановок с 2+ совпадениями',sum(r[-1] for r in comparisons),sum(r[-2] for r in comparisons),sum(v for k,v in hx.items() if k>=2)/sum(hx.values()))
# Sensitivity to the boundary between ochre, reddish brown and red.
alt=[]
for t,ratio in [(40,0),(40,1.25),(40,2),(60,1.25)]:
 def yes(r):
  R,G,B=r[-5:-2]
  return r[-1]=='G' if r[0]=='leaf' else R-G>=t and R-G>ratio*(G-B)
 ctrl={typ:sum(yes(r) for r in others if r[0]==typ) for typ in ('leaf','stem','root')}
 marked=[(yes(next(r for r in main if r[0]==site)),ctrl[typ]) for site,typ,*rest in comparisons]
 alt.append((t,ratio,*ctrl.values(),sum(x for x,_ in marked),sum(.5 if m==5 else int(x==(m>5)) for x,m in marked)))
table('boundary.tsv','threshold ratio green_leaf red_stem red_root correct_cue correct_type',alt)
