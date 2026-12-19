from encode import *
from statistics import mean
import sys
sys.path.insert(0,str(C/'reader'))
import reader as rd

def equiv(p):
 if p<=.5:return 0.
 return 1+p*math.log2(p)+((1-p)*math.log2(1-p) if p<1 else 0.)

def grade():
 diag={r['book']:r for r in load(C/'reader/diagnostics.tsv')}
 data=rd.read(C/'hide/text.tsv');mp={b:rd.aliases(v)for b,v in data.items()}
 books=defaultdict(list);out=[]
 for r,a in zip(load(C/'key.tsv'),load(C/'reader/guesses.tsv'),strict=True):
  b=r['book'];assert (b,r['item'])==(a['book'],a['item'])
  j,task=data[b][int(a['item'])-1];assert j==r['item']
  q,x,y=rd.tails(task,mp[b])
  guess=str(int(a['target']!=r['add']))
  def compare(f):return str(int(('A'if f(q,x)>=f(q,y)else'B')!=r['add']))
  local=compare(rd.score)
  first=compare(lambda q,x:rd.pair(q[0],x[0]))
  exact=compare(lambda q,x:sum(a==b for a,b in zip(q,x)))
  v=dict(book=b,item=j,mode=r['mode'],origin=r['origin'],goal=r['target'],guess=guess,local=local,first=first,exact=exact,loc=r['pos'])
  out.append(v);books[b].append(v)
 write(C/'judged.tsv',out)
 summary=[];group=[]
 for b,ls in books.items():
  g=lambda k:''.join(r[k]for r in ls)
  n=lambda k:sum(r[k]==r['origin']for r in ls)if ls[0]['origin']!='?'else ''
  summary.append(dict(book=b,mode=ls[0]['mode'],target=g('goal'),address=g('origin'),read=g('guess'),correct=n('guess'),base=n('local'),first=n('first'),exact=n('exact'),valid=diag[b]['valid'],meaning=diag[b]['meaning'],long=diag[b]['long_signal'],extend=g('guess').count('1')))
 write(C/'books.tsv',summary)
 for m in sorted(set(t['mode']for t in summary)):
  ls=[t for t in summary if t['mode']==m];n=len(ls)
  score=m not in ('real','noise')
  sums=lambda k:sum(int(r[k])for r in ls)
  group.append(dict(mode=m,books=n,items=n*24,valid=sums('valid'),meaning=sums('meaning'),long=sums('long'),extend=sums('extend'),**{k:sums(k)if score else ''for k in ('correct','base','first','exact')},whole=sum(r['correct']==24 for r in ls)if score else '',bits_per_book=round(24*equiv(sums('correct')/(24*n)),3)if score else ''))
 write(C/'results.tsv',group)
if __name__=='__main__':grade()
