from get import *
import itertools
def load(j):
 d={}
 for line in (D/f'J{j}.tsv').read_text().splitlines():
  key,x,u=line.strip().split()
  assert x in ('1','2','?') and key not in d and int(u) in range(4)
  d[key]=({'1':'k','2':'t','?':'-'}[x],int(u))
 assert len(d)==78
 return d
def calculate(rows):
 print('n',len(rows),'quires',len(set(z['q'] for z in rows)),'targets',Counter(z['image'] for z in rows))
 if not rows:return
 scores={}
 for name in ['vote','ZL','IT','k','t']:
  vals=defaultdict(int)
  for z in rows:vals[z['q']]+=int(z.get(name,name)==z['image'])
  scores[name]=vals
  print(name,sum(vals.values()),dict(vals))
 for name in ['ZL','IT','k','t']:
  d=[v-scores[name][q] for q,v in scores['vote'].items() if v!=scores[name][q]]
  s=sum(d)
  p=sum(sum(x*y for x,y in zip(d,h))>=s for h in itertools.product([-1,1],repeat=len(d)))/2**len(d)
  print('vote minus',name,s,'variable quires',len(d),'p',p)
J,K=load(1),load(2)
V={x['id']:x for x in tsv(D/'votes.tsv')}
Y=json.loads((D/'key.json').read_text())
out=[]
for x in Y:
 k=x['id'];a,u=J[k];b,v=K[k];vote=V[k]['vote']
 word=x['word'];base='t' if 't' in word else 'k';alt='t' if 't' in x['alt'] else 'k'
 assert (base==alt)==(x['role']=='check')
 out.append(dict(id=k,role=x['role'],q=x['quire'],locus=x['row'],zword=word,iword=x['alt'],ZL=base,IT=alt,J1=a,C1=u,J2=b,C2=v,image=a if a==b and min(u,v)>=2 else '-',vote=vote,left=V[k]['left'],right=V[k]['right']))
with (D/'review.tsv').open('w') as f:
 print(*out[0],file=f,sep='\t')
 for v in out:print(*v.values(),file=f,sep='\t')
for role in ('check','trial'):
 rows=[v for v in out if v['role']==role]
 print(role,len(rows),'both qualified',sum(x['image']!='-' for x in rows),'non-tie vote',sum(x['vote']!='-' for x in rows),'pair matrix',Counter((x['J1'],x['J2']) for x in rows))
 for j in ('J1','J2'):print(j,'ZL',sum(v[j]==v['ZL'] for v in rows),'IT',sum(v[j]==v['IT'] for v in rows),'skipped',sum(v[j]=='-' for v in rows))
 if role=='trial':
  print('qualified, incl abstentions (ZL, IT)',*(sum(v['image']==v[j] for v in rows if v['image']!='-') for j in ('ZL','IT')))
  calculate([v for v in rows if v['image']!='-' and v['vote']!='-'])
