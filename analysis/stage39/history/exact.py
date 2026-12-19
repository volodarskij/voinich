from corpus import *
def matrix(rows,key,wrap,stem):
 m=defaultdict(int);n=0
 for p,s in segments(rows,wrap):
  for j,(w,l,i) in enumerate(s):
   if key.get(w) not in (2,3):continue
   a={s[k][0]for k in (j-1,j+1)if 0<=k<len(s)and s[k][0]not in key}
   if not a:continue
   n+=1
   if stem:a={t[:2]for t in a}
   for t in a:m[t]|=1<<(n-1)
 return m,n
def solve(m,k):
 # Any best subset either includes the pivot or excludes it. Prune with total
 # residual degrees, and stronger independent upper bounds on disjoint pairs.
 best=0;choice=();calls=0
 def descend(words,slots,taken,count,acc):
  nonlocal best,choice,calls
  calls+=1
  # Cap all remaining gains by the individual uncovered counts.
  rank=sorted((((m[x]&~taken).bit_count(),x)for x in words),reverse=True)
  top=rank[:slots]
  if count+sum(t for t,x in top)<=best:return
  # Construct one feasible incumbent by a greedy pass.
  seen=taken;sel=[]
  for t,x in top:seen|=m[x];sel.append(x)
  if seen.bit_count()>best:best=seen.bit_count();choice=acc+tuple(sel)
  if count+sum(t for t,x in top)<=best or slots<=1:return
  # Lagrange upper bound. Downweight duplicate edges in the truncated top-k list.
  if len(rank)>slots:
   lam=rank[slots][0]
   cap=count+lam*slots;u=0;red=0
   for t,x in top:
    if t<=lam:break
    gain=t-lam
    cap+=gain
    # Shared edges of two high-gain words are lost or one of those words
    # is left out. A matching among conflicts gives a safe deduction.
    if not u&m[x]&~taken:u|=m[x]
   used=set()
   for i,(t,x)in enumerate(top):
    if t<=lam:break
    if x in used:continue
    for s,y in top[i+1:]:
     if s<=lam:break
     if y in used:continue
     d=(m[y]&m[x]&~taken).bit_count()
     if d:
      red+=min(t-lam,s-lam,d);used.update((x,y));break
   if cap-red<=best:return
  # Include largest residual column first. Lexical tie breaking.
  t,x=rank[0];rest=[y for s,y in rank[1:] if s]
  if not t:return
  descend(rest,slots-1,taken|m[x],count+t,acc+(x,))
  descend(rest,slots,taken,count,acc)
 descend(sorted(m),k,0,0,())
 bit=0
 for w in choice:bit|=m[w]
 assert bit.bit_count()==best and len(choice)<=k
 return best,choice,calls
def test(id,rows,key,wrap=False,stem=False):
 m,n=matrix(rows,key,wrap,stem);totals=sorted((s.bit_count()for s in m.values()),reverse=True)
 low=next(k for k in range(1,n+1)if sum(totals[:k])*2>=n)
 memo={}
 def answer(k):
  if k not in memo:memo[k]=solve(m,k)
  return memo[k][0]
 for k in [1,3,5,10]:answer(k)
 while answer(low)*2<n:low+=1
 out=[]
 for k,(value,sel,calls)in sorted(memo.items()):
  out.append(dict(book=id,wrap=int(wrap),stem=int(stem),n=n,k=k,upper=min(sum(totals[:k]),n),best=value,minimum_half=low,calls=calls,words=' '.join(sel)))
 print(id,wrap,stem,n,low,[answer(k)for k in [1,3,5,10]],flush=True)
 return out
if __name__=='__main__':
 table=[]
 for id in (*PILOT,'k1','so1','wo11','n1','ka3'):
  table+=test(id,tei(id),NUM)
 for b in ['ZL','IT']:
  for k,kw in [('all',{}),('M',dict(only='M')),('T',dict(only='T')),('noM',dict(exclude='M')),('join',dict(join=True))]:
   table+=test(b+'_'+k,ms(b,**kw),fam())
  table+=test(b+'_all',ms(b),fam(),wrap=True)
  table+=test(b+'_all',ms(b),fam(),stem=True)
 write(D/'exact.tsv',table)
