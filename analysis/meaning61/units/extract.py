from collections import defaultdict
import zipfile,json,re,csv
with zipfile.ZipFile('../../stage30/refs/explorer.zip') as z,open('slots.tsv','w') as out:
 w=csv.writer(out,delimiter='\t');w.writerow('source quire word pos prefix middle suffix first'.split())
 for k in sorted(z.namelist()):
  if not re.fullmatch(r'data/v1/folio/f\d+[rv]\d*\.json',k):continue
  f=json.loads(z.read(k));words=f['words']
  L=defaultdict(list);G=defaultdict(list)
  for i,u in enumerate(words):L[u[1]].append(i)
  for i,c,b,t,*rest in f['glyphs']:G[i].append(c if t=='T1' else '?')
  for j,l in enumerate(f['lines']):
   if l[1]!='P':continue
   for i,idx in enumerate(L[j]):
    for src,word in [('T1',''.join(G[idx])),('ZL',words[idx][3] or '')]:
     m=re.fullmatch(r'(qo|o|)([kt])([a-z]+)',word)
     if not m:continue
     x,y,s=m.groups()
     first=G[idx][len(x)+1] if src=='T1' and ''.join(G[idx][:len(x)+1])==x+y else s[0]
     w.writerow([src,f['quire'],words[idx][0],0 if i==0 else 2 if i==len(L[j])-1 else 1,x or '-',y,s,first])
