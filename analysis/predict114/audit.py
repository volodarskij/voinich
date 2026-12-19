from pathlib import Path
import csv,zipfile,json,re
from collections import defaultdict,Counter
P=Path(__file__).resolve().parent
z=zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip')
words={};boxes={}
for p in ['f113r','f113v','f114r','f114v']:
 f=json.loads(z.read('data/v1/folio/'+p+'.json'))
 for w in f['words']:words[w[0]]=w
 for j,c,box,*_ in f['glyphs']:
  if c in ['t','k']:boxes.setdefault(f['words'][j][0],[]).append((c,box))
rows=[]
for r in csv.DictReader(open(P/'cases.tsv'),delimiter='\t'):
 if r['book']!='ZL' or r['task']!='char':continue
 key=r['page']+'.'+r['line']+'.w'+r['word'];w=words[key];s=r['mask'].replace('_',r['actual']);i=int(r['index'])-1
 a,b,c=w[3:6]
 def alt(t):
  return t[i] if t and len(t)==len(s) and re.fullmatch('[a-z]+',t) and t[:i]+t[i+1:]==s[:i]+s[i+1:] else '?'
 if a!=s:b=c=None
 pred=r['prediction'];err=pred!=s[i]
 rows.append([key,i+1,s,b,c,s[i],alt(b),alt(c),pred,r['extra'],int(err),r['confidence']])
print('unmatched',sum(words[t[0]][3]!=t[2] for t in rows))
with open(P/'audit.tsv','w') as f:
 out=csv.writer(f,delimiter='\t');out.writerow('id index ZL IT RF actual ITchar RFchar context extra error confidence'.split());out.writerows(rows)
for m in [8,9]:
 for title,sub in [('all',rows),('t->k',[t for t in rows if t[5]=='t' and t[m]=='k']),('high',[t for t in rows if float(t[-1])>=.9])]:
  if title=='high' and m==9:continue
  print(m,title,len(sub),sum(t[m]!=t[5] for t in sub))
  for j in (6,7):
   print(j,Counter(('unclear' if t[j]=='?' else 'same' if t[j]==t[5] else 'diff', 'ok' if t[m]==t[5] else 'rescued' if t[m]==t[j] else 'err') for t in sub))
  agree=[t for t in sub if t[5]==t[6]==t[7]]
  print('unanimous',len(agree),sum(t[m]!=t[5] for t in agree))
print([t for t in rows if t[5]=='t' and t[8]=='k' and t[6]==t[7]=='k'][:2])
