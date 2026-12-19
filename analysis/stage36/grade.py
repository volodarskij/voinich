from recipe import *
from statistics import median
# Empirical binary information of the full-permutation decision against 1/24.
def bits(p):
 return sum(x*math.log2(x/y)for x,y in ((p,1/24),(1-p,23/24)) if x>0) if p>1/24 else 0
def grade():
 key=load(C/'address.tsv')
 guesses=load(C/'reader/guesses.tsv')
 inputs=load(C/'hide/input.tsv')
 meta={x['book']:x for x in load(C/'reader/metrics.tsv')}
 assert len(key)==len(guesses)==len(inputs)==3880
 books=defaultdict(list);runs=defaultdict(list);choices=[]
 for k,r,i in zip(key,guesses,inputs):
  assert all(k[t]==r[t]==i[t]for t in ['book','group','item'])
  b=k['book']
  assert r['valid']==meta[b]['valid']
  x=dict(**k,guess=r['target'],valid=r['valid'],model=meta[b]['model'],correct=int(k['target']==r['target']) if k['target']!='-'else '',letters=len(i['head']+i['body'].replace(' ','')),words=1+len(i['body'].split()))
  books[b].append(x);choices.append(x)
 write(C/'answers.tsv',choices)
 scores=[]
 for b,ls in books.items():
  mode=ls[0]['mode'];d=meta[b]
  correct=[]
  assert len(ls)==40
  for i in range(0,40,4):
   chunk=ls[i:i+4]
   assert len(set(q['group']for q in chunk))==1 and sorted(q['guess']for q in chunk)==list('ABCD')
   if mode!='noise':
    assert sorted(q['target']for q in chunk)==list('ABCD')
    correct.append(sum(q['correct']for q in chunk))
  total=dict(book=b,mode=mode,method=d['model'],valid=int(d['valid']),copy=int(d['model']=='copy'),accepted_except_copy=int(d['model']!='copy' and d['valid']=='1'),exact=d['exact'],ties=d['ties'],right=sum(correct) if correct else '',complete=correct.count(4) if correct else '',chars=sum(x['letters']for x in ls),words=sum(x['words']for x in ls),different=len(set(r['source']for r in ls)))
  scores.append(total);runs[mode].append(total)
 write(C/'score_books.tsv',scores)
 rows=[]
 for m,ls in sorted(runs.items()):
  n=len(ls)
  def tot(k):return sum(r[k]for r in ls)
  has=m!='noise'
  rows.append(dict(mode=m,n=n,calls=tot('valid'),copy=tot('copy'),calls_except_copy=tot('accepted_except_copy'),hits=tot('right') if has else '',acc=round(tot('right')/(40*n),5)if has else '',groups=tot('complete') if has else '',fraction=round(tot('complete')/(10*n),5)if has else '',bits=round(bits(tot('complete')/(10*n)),4) if has else '',words=median(r['words']for r in ls),letters=median(r['chars']for r in ls),distinct=median(r['different']for r in ls)))
 write(C/'score.tsv',rows)
if __name__=='__main__':grade()
