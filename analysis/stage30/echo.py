from iv import *
from collections import defaultdict,Counter
import itertools,csv,random,math
def occurrences(r):
 for i,t in enumerate(r.words):
  if t:yield i,t
  if i and t and r.words[i-1] and r.cuts[i-1]=='.':yield i,r.words[i-1]+t
def test(book,which):
 rows=read(book,True);labs=defaultdict(lambda:defaultdict(list));ph=defaultdict(list)
 for r in rows:
  if not (r.q=='M' and r.ill=='B' if which=='M' else r.ill!='P' if which=='nonP' else r.ill=='P'):continue
  if r.kind=='P0':ph[r.p].append(r)
  if r.kind in ['Ln','Lt'] if which=='M' else r.kind.startswith('L'):
   s=''.join(r.words)
   if all(r.words) and len(s)>=4:labs[r.p][s].append(r.name)
 panels=[p for p in labs if p in ph];pars=[];hits=[];allmatches={};rare=Counter(w for r in rows if r.kind=='P0' for _,w in occurrences(r))
 for p in panels:
  para=[]
  for r in ph[p]:
   if r.start:para=[]
   para.append(r)
   if r.end:
    if len(para)>=3 and para[0].start:pars.append(para)
    para=[]
  for q in panels:
   matched=set()
   for r in ph[p]:
    for i,t in occurrences(r):
     if t in labs[q]:
      matched.add(r.name)
      if q==p:hits.append((r.name,i+1,t,rare[t],','.join(labs[p][t]),int(i==len(r.words)-1)))
   allmatches[p,q]=len(matched)
 ends={name for name,i,t,n,l,e in hits if e};pos={r.name:len(para)-i for para in pars for i,r in enumerate(para)}
 with (B/f'echo_{which}_{book}.tsv').open('w') as f:
  print('prose','ends_at','form','book_P0_freq','label','line_end','row_from_end',sep='\t',file=f)
  for h in hits:print(*h,pos.get(h[0],'-'),sep='\t',file=f)
 pmf=[1.0];obs=0;examples=[]
 for para in pars:
  s=sum(r.name in ends for r in para[:-1])
  if not s:continue
  if para[-2].name in ends:obs+=1;examples.append(para[-2].name)
  q=s/(len(para)-1);pmf=[a*(1-q)+b*q for a,b in zip(pmf+[0],[0]+pmf)]
 print(book,which,len(panels),'panels',sum(sum(map(len,labs[p].values())) for p in panels),'labels',len(pars),'paragraphs',sum(len(t)-1 for t in pars),'eligible lines')
 print('line-end events eligible',sum(pos.get(l,0)>1 for l in ends),'penultimate',obs,'events',examples,'expected %.4f p %.5f'%(sum(i*x for i,x in enumerate(pmf)),sum(pmf[obs:])))
 own=sum(allmatches[p,p] for p in panels)
 rng=random.Random(20261213);n=9999
 null=[sum(allmatches[p,q] for p,q in zip(panels,rng.sample(panels,len(panels)))) for _ in range(n)]
 print('all positions lines',own,'expected %.4f p %.5f'%(sum(null)/n,(1+sum(v>=own for v in null))/(1+n)))
if __name__=='__main__':
 for book in ['ZL','IT']:
  for which in ['M','nonP','pharma']:test(book,which)
