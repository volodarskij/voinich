from measure_top import *
from review import ratings
def main():
 a,b=[ratings(HERE,j) for j in [1,2]]
 raw=load(HERE/'observed.tsv')
 assert set(a)==set(b)=={r['card'] for r in raw}
 for r in raw:
  k=r['card'];x,u=a[k];y,v=b[k]
  r['R1']=x+str(u);r['R2']=y+str(v)
  decision='?'
  if min(u,v)>=2:
   if x==y=='B':decision='B'
   elif x in 'DT' and y in 'DT':decision='O'
  r['joint']=decision
 write(HERE/'verified.tsv',raw)
 print('agreement',sum(a[k][0]==b[k][0] for k in a),'/',len(a))
 for tag in ['A','rest']:
  rows=[r for r in raw if (r['q']=='A')==(tag=='A') and r['usable']=='1']
  gaps=[r for r in rows if r['gap']=='1'];z={r['id']:r for r in rows if r['gap']=='0'}
  print(tag)
  for group in [gaps,list(z.values())]:
   print('n',len(group),'readers',sorted(Counter((r['R1'][0],r['R2'][0]) for r in group).items()))
   print('joint vs dark',sorted(Counter((r['joint'],int(float(r['shade'])>=1)) for r in group).items()))
  print('gaps',Counter(r['joint'] for r in gaps))
  q=sorted(set(r['q'] for r in gaps));print('B/all',[(i,sum(r['q']==i and r['joint']=='B' for r in gaps),sum(r['q']==i for r in gaps)) for i in q])
  pairs=[(r,z[r['pair']]) for r in gaps if r['pair'] in z and '?' not in [r['joint'],z[r['pair']]['joint']]]
  if pairs:
   zz=np.array([[int(a0['joint']=='O')-int(b0['joint']=='O') for a0,b0 in pairs]])
   print('pairs',len(pairs),sorted(Counter((a0['joint'],b0['joint']) for a0,b0 in pairs).items()),'p',refperm(zz,[a0['q'] for a0,b0 in pairs])[0])
  print('strong',[(r['id'],r['card'],r['word']) for r in gaps if r['joint']=='B' and float(r['large'])<.75])
  print('dark B',[(r['id'],r['card']) for r in gaps if r['joint']=='B' and float(r['shade'])>2.5])
  print('clear O',[(r['id'],r['card']) for r in gaps if r['joint']=='O' and float(r['shade'])<1])
  print('D/D',[(r['id'],r['card']) for r in gaps if r['R1'][0]==r['R2'][0]=='D'])
if __name__=='__main__':main()
