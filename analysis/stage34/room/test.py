from pathlib import Path
import os,sys
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent))
from source import *
import numpy as np
Z,I=[{r.name:r for r in read(book) if r.kind in ('P0','P1')} for book in ('ZL','IT')]
# Alignment via IVTFF locus; IT endpoints use the geometric end of the same ZL line.
by_page=defaultdict(list)
for r in Z.values():by_page[r.p].append(r)
def geom():
 g={}
 for p,rr in by_page.items():
  d=fol(p)
  boxes={a[0]:a[2] for a in d['words'] if a[2]}
  widths=[b[2]-b[0] for k,b in boxes.items() if k.split('.w')[0] in Z and b[2]>b[0]]
  if not widths:continue
  scale=float(np.median(widths))
  tr={r.name:[boxes.get(f'{r.name}.w{i+1}') for i in range(len(r.words))] for r in rr}
  ref={r.name:tr[r.name][-1][2] for r in rr if tr[r.name][-1] and not r.end}
  clean=int(rr[0].ill in ('S','T') and not any('<->' in r.cuts for r in rr))
  for r in rr:
   b=tr[r.name]
   others=[x for k,x in ref.items() if k!=r.name]
   margin=np.quantile(others,.90) if len(others)>=5 else np.nan
   def distance(a):return float((margin-a[2])/scale) if a else np.nan
   gaps=[(v[0]-u[2])/scale if u and v else np.nan for u,v in zip(b,b[1:])]
   g[r.name]=dict(scale=scale,clean=clean,ref=len(others),slack=distance(b[-1]),prev=distance(b[-2]) if len(b)>1 else np.nan,grade=d['grade'],margin=margin,box=b[-1],gaps=gaps)
 return g
G=geom()
def prepare(book,R):
 data=[]
 for key,r in R.items():
  if key not in G:continue
  g=G[key]
  for j,w in enumerate(r.words):
   if not w:continue
   last=int(j==len(r.words)-1)
   role=('end' if r.end else 'line') if last else ('cut' if r.cuts[j]=='<->' else 'other' if r.cuts[j]=='<~>' else 'in')
   gap=g['gaps'][j] if book=='ZL' and not last else np.nan
   same=int(key in I and Z[key].cuts.count('<->')==I[key].cuts.count('<->')==1)
   data.append(dict(id=key,index=j+1,q=r.q,p=r.p,ill=r.ill,kind=r.kind,role=role,word=w,tail=w[-1],n=len(r.words),gap=gap,same=same,ix=j,last=last,initial=int(r.start),**{k:g[k] for k in ('slack','prev','clean','scale','grade','margin','box')}))
 write(book+'_words.tsv',data)
 return data
def analysis(book,data):
 def col(k):return np.array([d[k] for d in data])
 p,q,role,tail,ill,slack,prev,clean,last,gap,same,n,ix,initial,grade,id_=map(col,'p q role tail ill slack prev clean last gap same n ix initial grade id'.split())
 clean=clean==1
 A=role=='line'; E=role=='end'; U=role=='in'; D=role=='cut'; L=A|E
 tests=[]
 def add(name,x,y):tests.append((name,x,y))
 add('ongoing_vs_inner',A,U)
 add('lastpara_vs_inner',E,U)
 add('cut_vs_inner',D,U)
 add('cut_vs_ongoing',D,A)
 add('cut_same_vs_inner',D&(same==1),U)
 add('cut_same_vs_ongoing',D&(same==1),A)
 add('cut_wide_vs_inner',D&(gap>=1),U)
 add('cut_wide_vs_ongoing',D&(gap>=1),A)
 add('same_line_cut_vs_inner',D,U)
 add('same_line_cut_vs_ongoing',D,A)
 add('same_line_ongoing_vs_inner',A,U)
 add('same_line_lastpara_vs_inner',E,U)
 add('same_line_clean_lastpara_spare3_vs_inner',E&clean&(slack>=3),U&clean)
 add('clean_both_lastpara_spare3_vs_inner',E&clean&(slack>=3),U&clean)
 add('stars_only_spare3_vs_inner',E&(ill=='S')&(slack>=3),U&(ill=='S'))
 add('same_line_cut_wide_vs_ongoing',D&(gap>=1),A)
 add('same_line_cut_single_both_vs_ongoing',D&(same==1),A)
 add('same_line_cut_single_both_wide_vs_ongoing',D&(same==1)&(gap>=1),A)
 for name,mask in [('all',L),('ongoing',A),('lastpara',E),('clean',L&clean),('clean_ongoing',A&clean),('clean_lastpara',E&clean),('herbal',A&(ill=='H')),('bio',A&(ill=='B')),('good',A&np.isin(grade,['A','B']))]:
  add(name+'_close_vs_spare',mask&(slack<=.5),mask&(slack>=1.5))
  add(name+'_prevclose_vs_prevspare',mask&(prev<=1),mask&(prev>=2))
  add(name+'_spare_vs_inner',mask&(slack>=1.5),U)
  add(name+'_spare3_vs_inner',mask&(slack>=3),U)
  add(name+'_short_vs_inner',mask&(n<=4),U)
  add(name+'_short_vs_long',mask&(n<=4),mask&(n>=8))
 # MH-standardized risk ratios for incident proportions; resample whole pages
 results=[]
 for name,x,y in tests:
  if not x.any(): continue
  if name.startswith('same_line_'): groups=[('line',id_)]
  else: groups=[('p',p),('q',q)]
  for control,g in groups:
   rng=np.random.default_rng(3307)
   d=x|y
   ids,idx=np.unique(g[d],return_inverse=True)
   a=np.bincount(idx,weights=x[d]); b=np.bincount(idx,weights=y[d]);keep=(a*b)>0
   if not keep.any():continue
   a,b=a[keep],b[keep]
   pages=np.unique(p[d][keep[idx]])
   if control=='q':cluster=np.arange(len(a))
   else:cluster=np.unique([u.split('.')[0] for u in ids[keep]],return_inverse=True)[1]
   count=cluster.max()+1
   BS=rng.multinomial(count,np.full(count,1/count),size=3000)
   for chars in ('mg','m','g','n','r','l','y','s','d'):
    z=np.isin(tail[d],list(chars))
    h=np.bincount(idx,weights=x[d]&z)[keep]; k=np.bincount(idx,weights=y[d]&z)[keep]
    H=np.bincount(cluster,weights=h*b/(a+b)); K=np.bincount(cluster,weights=k*a/(a+b))
    rr=sum(H)/sum(K) if sum(K)>0 else np.nan
    ci=(np.nan,np.nan)
    if min(h.sum(),k.sum())>=5 and count>=5:
     ci=np.quantile((BS@H)/np.maximum(1e-15,BS@K),[.025,.975])
    results.append(dict(test=name,control=control,tail=chars,pages=len(pages),strata=len(a),exphit=int(h.sum()),expn=int(a.sum()),refhit=int(k.sum()),refn=int(b.sum()),rr=round(rr,3),low=round(ci[0],3),high=round(ci[1],3)))
 write(book+'_comparisons.tsv',results)
 for r in results:
  if r['control']=='q' or r['tail']!='mg':continue
  print(book,*r.values())
 table=[]
 for group,g in [('all',L|U|D),('clean',clean),('herbal',ill=='H'),('bio',ill=='B')]:
  for ro in ('in','cut','line','end'):
   for t,v,breaks in [('slack',slack,[-np.inf,-.5,0,.5,1,1.5,2,3,5,np.inf]),('prev',prev,[-np.inf,.5,1,1.5,2,2.5,3,4,6,np.inf])]:
    for l,h in [('all','all')]+list(zip(breaks,breaks[1:])):
     w=g&(role==ro)
     if l!='all':
      if ro in ('in','cut'):continue
      w=w&(v>l)&(v<=h)
     if w.any():table.append(dict(group=group,role=ro,measure=t,lo=l,hi=h,total=w.sum(),**{s:np.isin(tail[w],list(s)).sum() for s in ('mg','m','g','n','r','l','y','s','d')}))
 write(book+'_bins.tsv',table)
if __name__=='__main__':
 for b,r in [('ZL',Z),('IT',I)]:analysis(b,prepare(b,r))
