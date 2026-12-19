from flourish import *
from itertools import product
def readmeasure(name):
 scores={r['sample']:r for r in load(F/name/'x.tsv')}
 key=load(F/'key.tsv')
 assert sorted(scores)==sorted(k['sample']for k in key)
 lines=defaultdict(dict)
 stars={r['loc']:r['star'] for r in load(F/'refs/lines_scored.tsv') if r['book']=='ZL' and r['map']=='nearest'}
 stars.update({r['loc']:r['truth'] for r in load(F/'refs/scored.tsv') if r['key']=='nearest'})
 for k in key:
  r=scores[k['sample']]
  if not (r['tip'] and r['body']):continue
  t=int(r['tip'])-int(r['body'])
  lines[k['line']][k['kind']]=dict(**k,t=t,confidence=r['confidence'])
 pairs=[]
 for line,z in sorted(lines.items()):
  if 'lead' not in z:continue
  a=z['lead']
  for kind in ('inside','word'):
   if kind not in z:continue
   b=z[kind]
   pairs.append(dict(observer=name,line=line,q=a['q'],kind=kind,glyph=a['glyph'],star=stars.get(line,''),
          first=a['word'],other=b['word'],left=a['sample'],right=b['sample'],x=a['t'],y=b['t'],diff=a['t']-b['t'],
          confident=int(all(x['confidence']!='unsure' for x in (a,b)))))
 return pairs
def results(name):
 pairs=readmeasure(name);rows=[]
 for kind in ('inside','word'):
  for part in ('all','T','notT','star','confident','top','lower'):
   v=[p for p in pairs if p['kind']==kind and dict(all=True,T=p['q']=='T',notT=p['q']!='T',star=p['star']=='1',confident=p['confident'],top=p['line'].endswith('.1'),lower=not p['line'].endswith('.1'))[part]]
   if not v:continue
   for cut in (55,45,65):
    by=Counter();w=l=0
    for p in v:
     a=int(p['x']>=cut);b=int(p['y']>=cut);by[p['q']]+=a-b
     w+=int(a>b);l+=int(b>a)
    obs=sum(by.values());mass=[sum(x*y for x,y in zip(z,by.values()))for z in product((-1,1),repeat=len(by))]
    rows.append(dict(observer=name,kind=kind,part=part,cut=cut,n=len(v),lead=sum(p['x']>=cut for p in v),
         ctrl=sum(p['y']>=cut for p in v),wins=w,loss=l,ties=len(v)-w-l,excess=round(obs/len(v),6),
         accuracy=round(.5+.5*obs/len(v),6),median_A=median(p['x']for p in v),median_B=median(p['y']for p in v),
         longer=sum(p['diff']>0 for p in v),equal=sum(p['diff']==0 for p in v),blocks=len(by),
         plus=sum(x>0 for x in by.values()),p=round(sum(x>=obs for x in mass)/len(mass),7),
         by=' '.join(k+str(val)for k,val in sorted(by.items()))))
 return pairs,rows
if __name__=='__main__':
 pairs=[];tables=[];vals={}
 for name in ('read','second'):
  if not (F/name/'x.tsv').exists():continue
  p,t=results(name)
  pairs+=p;tables+=t
  vals[name]={r['sample']:int(r['tip'])-int(r['body']) for r in load(F/name/'x.tsv') if r['tip'] and r['body']}
 write(F/'pairs.tsv',pairs);write(F/'result.tsv',tables)
 if len(vals)==2:
  a,b=vals.values();indices=sorted(set(a)&set(b))
  comparison=[dict(sample=k,t1=a[k],t2=b[k],err=abs(a[k]-b[k]),same=int((a[k]>=55)==(b[k]>=55)))for k in indices]
  print('agreement',sum(v['same'] for v in comparison),len(comparison),median(v['err']for v in comparison))
  write(F/'agreement.tsv',comparison)
