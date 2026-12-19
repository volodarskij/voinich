from read import *
from math import log2
private=B/'hblind/private'
sys.path.insert(0,str(private))
import build
ans=json.loads((private/'key.json').read_text())
texts=json.loads((B/'hblind/trials.json').read_text())
pred=json.loads((D/'predictions.json').read_text())
audit=json.loads((private/'audit.json').read_text())['trials']
total=defaultdict(Counter)
data={z:build.corpus(z)[0] for z in ('la','en','de')}
with (D/'details.tsv').open('w') as f:
 print('id','family','language','condition','key','forced_guess','mode','declared','correct_items','bits','peak','found_pairs','true_pairs','true_covered','total_coded','oracle_forced','oracle_claim','items_available',sep='\t',file=f)
 for a,p,r,g in zip(ans,pred,texts,audit,strict=True):
  assert a['id']==p['id']==r['id']==g['id']
  family=a['family'];lang=a['language'];k=a['answer'];b=p['answer'];yes=p['claim'];c=Counter(trials=1,declared=int(yes))
  n=bits=tie=oh=oc=avail='-'
  inv={u:key for key,l in g['table'].items() for u in l}
  u=sum(x in inv and z in inv and inv[x]==inv[z] for x,z in p['pairs'].items())//2
  rows=[data[lang][i] for i in g['donors']]
  cnt=Counter(''.join(w for _,art in rows for w in art))
  covered=sum(ct*sum(x in p['pairs'] and inv.get(p['pairs'][x])==ch for x in g['table'][ch])/len(g['table'][ch]) for ch,ct in cnt.items())
  c.update(dict(correct_pairs=u,total_pairs=len(p['pairs'])//2,covered=covered/cnt.total()))
  if k is not None:
   i=P.index(tuple(k));bits=log2(120*p['probs'][i]);n=sum(u==v for u,v in zip(k,b))
   lab=[x[0] for x in rows];art=[x[1] for x in rows]
   perm=art[:12]+[art[12+j] for j in g['shuffle']]
   o=solve(dict(labels=lab,articles=perm,id=a['id']),s='')
   oh=list(o['answer'])==k;oc=oh and o['claim']
   avail=sum(any(w==t or (min(len(w),len(t))>=4 and abs(len(w)-len(t))<=2 and w[:max(4,len(w)-2,len(t)-2)]==t[:max(4,len(w)-2,len(t)-2)]) for t in aa) for w,aa in rows[12:])
   c.update(dict(right_declared=int(k==b and yes),forced_correct=int(k==b),pairs=n,bits=bits,raw_correct=int(oh),raw_declare_correct=int(oc),available=avail))
  if yes and k!=b:c['false']+=1
  for cat in ([family,family+'/'+lang,'all','@'+lang] if k else ['null',a['condition']]):total[cat].update(c)
  seq=lambda arr: ''.join(map(str,arr)) if arr else '-'
  print(a['id'],family,lang,a['condition'],seq(k),seq(b),p['starts'],yes,n,bits,'%.5f'%max(p['probs']),len(p['pairs'])//2,u,round(covered,1),cnt.total(),oh,oc,avail,sep='\t',file=f)
for fam in sorted(total):
 t=total[fam]
 print(fam,' '.join(k+'='+str(round(v if k!='covered' else v/t['trials'],3)) for k,v in t.items()))
