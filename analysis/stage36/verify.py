from layout import *
from read_loop import choose
from fractions import Fraction
from PIL import Image
def main():
 images=list(B.rglob('*.jpg'))
 for f in images:
  with Image.open(f)as im:im.verify()
 a=load(B/'flourish/key.tsv');s={k['sample']:k for k in a}
 for name in ['read','second']:
  d={r['sample']:r for r in load(B/'flourish'/name/'x.tsv')}
  r=[t for t in load(B/'flourish/pairs.tsv') if t['observer']==name and t['kind']=='inside']
  tally=Counter()
  for t in r:
   i,j=t['left'],t['right']
   assert s[i]['line']==s[j]['line']==t['line'] and s[i]['glyph']==s[j]['glyph']
   def x(k):return (int(d[k]['tip']),int(d[k]['body']))
   v=choose(*x(i),*x(j))
   assert choose(*x(j),*x(i))=={1:2,2:1,0:0}[v]
   tally[v]+=1
  assert tally==Counter({1:18,0:33})
 h=load(B/'event/blocks.tsv');z=[t for t in h if t['book']=='ZL' and t['p']not in pilot]
 assert sum(int(t['overlap'])for t in z)==9
 assert sum(Fraction(int(t['starts'])*int(t['window']),int(t['n']))for t in z)==Fraction(51,8)
 s=load(B/'event/pdf.tsv');s=[t for t in s if t['book']=='ZL']
 assert sum(int(t['cases'])for t in s)==int(s[0]['all'])
 assert round(sum(int(t['cases'])for t in s if int(t['k'])>=9)/int(s[0]['all']),6)==.124517
 labels=load(B/'gesture/figures.tsv');k=load(B/'knee/knee.tsv')
 assert sorted(t['id']for t in k)==sorted(t['id']for t in labels)
 assert len(k)==232 and sum(t['event']=='Y' for t in k)==12
 heads=[r for r in load(B/'clue/comparisons.tsv') if (r['run'],r['rule'],r['method'],r['body'])==('ZL-p','drop','tri','all')]
 g=defaultdict(list)
 for r in heads:g[r['group']].append(float(r['score']))
 assert len(heads)==495 and len(g)==55 and round(np.mean([np.mean(t)for t in g.values()]),6)==.444671
 scripts=load(B/'clue/answers.tsv')
 assert len(scripts)==3880
 for m,hits,ok in [('damage',468,10),('rubric',516,12),('twins',459,9),('real',11,0),('copy',616,16),('final',353,0),('noise',0,0)]:
  q=[r for r in scripts if r['mode']==m]
  assert sum(t['target']==t['guess']for t in q)==hits
  assert len({t['book']for t in q if t['valid']=='1'})==ok
 assert len([r for r in load(B/'edge/observed.tsv') if r['first']=='0' and r['flag']=='1'])==5
 print(len(images),'JPG files, 2 blind observers, alignment, 232 figures, real headings and blind assignments checked')
if __name__=='__main__':main()
