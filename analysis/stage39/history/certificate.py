"""A short, separately checkable upper bound. No optimizer, no randomization."""
from corpus import *
from itertools import combinations
def cases(id):
 out=[]
 for r in read(id):
  if not r.kind.startswith('P'):continue
  for i,word in enumerate(r.words):
   if word not in ['dain','daiin']:continue
   def adjacent(j):
    if j<0 or j>=len(r.words) or r.cuts[min(i,j)]not in ['.',',']:return ''
    return r.words[j] if r.words[j]not in ('dan','dain','daiin','daiiin')else ''
   l,u=adjacent(i-1),adjacent(i+1)
   if l or u:out.append(dict(source=id,name=r.name,index=i+1,w=word,left=l,right=u))
 return out
def main():
 cert=[];occ=[];degrees=[]
 for id in ['ZL','IT']:
  rows=cases(id)
  g=[{r['left'],r['right']}-{''}for r in rows]
  for threshold in [4,15,18]:
   d=Counter(x for group in g for x in group);paid=0
   for r,group in zip(rows,g):
    mark=(len(group)==2 and all(d[x]>threshold for x in group))
    if mark:paid+=1;d.subtract(group)
    r[f'paid{threshold}']=int(mark)
   excess=sum(max(0,v-threshold)for v in d.values())
   for w,n in sorted(d.items()):degrees.append(dict(source=id,threshold=threshold,word=w,residual=n,excess=max(0,n-threshold)))
   for r in load(D/'exact.tsv'):
    if r['book']!=id+'_all'or r['wrap']!='0'or r['stem']!='0':continue
    k=int(r['k'])
    if k not in ({4:[int(r['minimum_half'])-1,int(r['minimum_half'])],15:[10],18:[5]}[threshold]):continue
    sel=set(r['words'].split())
    hit=sum(bool(u&sel)for u in g)
    cap=paid+excess+threshold*k
    assert len(sel)<=k and hit==int(r['best'])==cap and int(r['n'])==len(g)
    cert.append(dict(source=id,N=len(g),k=k,marked=paid,threshold=threshold,excess=excess,cap=cap,achieved=hit,witness=r['words']))
  occ+=rows
 write(D/'certificate.tsv',cert);write(D/'positions.tsv',occ);write(D/'degree.tsv',degrees)
if __name__=='__main__':main()
