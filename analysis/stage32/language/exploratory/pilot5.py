exec(open('pilot2.py').read().split('for k in range(-3,5)')[0])
L=[]
for r in rs:
 for j,w in enumerate(r.words):
  if not w or j==0 or j==len(r.words)-1 or not r.words[j-1] or '<->' in r.cuts[j-1:j+1]:continue
  v=r.words[j-1]
  l='start' if j==1 else 'cut' if r.cuts[j-2]=='<->' else 'mid'
  L.append((r.q,r.p,r.lang,l,v,w,cat(v),v[-1],prefix(w),cat(w),len(r.words)-j-1))
for col in [[2],[7],[6],[0],[10]]:
 for key in sorted(set(row[col[0]] for row in L)):
  tt=[[row for row in L if row[col[0]]==key and row[3]==l] for l in ('start','cut','mid')]
  if len(tt[1])<8:continue
  print(key,' '.join(f"{l}{len(t):4} #{sum(row[9]=='#' for row in t)/len(t):.2f} o{sum(row[9]=='o' for row in t)/len(t):.2f}" for t,l in zip(tt,['S','C','M']) if t))
for l in ['start','cut','mid']:
 t=[row for row in L if row[3]==l]
 print(l,len(t),C(row[8] for row in t if row[9]=='#'))
print([(r[4],r[5])for r in L if r[9]=='#' and r[3]=='cut'])
