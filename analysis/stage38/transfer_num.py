from counts import *
import re
def parse(ed,join):
 out=[];pool=defaultdict(list)
 for r in read(ed,join):
  if not r.kind.startswith('P'):continue
  slots=[]
  for i,w in enumerate(r.words):
   m=re.fullmatch(r'(.*)a(i*)n',w)
   if not w or m:slots.append(-1)
   else:slots.append(len(pool[r.p]));pool[r.p].append(w)
  for i,w in enumerate(r.words):
   m=re.fullmatch(r'(.*)a(ii?)n',w)
   if not m:continue
   pre=m[1];k=len(m[2]);other=pre+'a'+'i'*(3-k)+'n'
   for j in range(i+1,min(i+8,len(slots))):
    if r.words[j]!=other:continue
    for kind,idx in [('next',[]),('link',[i+1]),('unit',[i+1,j+1])]:
     if kind=='next'and j!=i+1 or kind=='link'and j!=i+2 or kind=='unit'and (j<i+2 or j+1>=len(slots)):continue
     a=max([j]+idx)
     if not all(r.words[i:a+1])or any(t in ('<->','<~>')for t in r.cuts[i:a]):continue
     seq=[r.words[v]for v in idx]
     match=seq==(['dy']if kind=='link'else ['chey','chey']if kind=='unit'else [])
     out.append(dict(q=r.q,p=r.p,bifolio=fol(r.p)['bifolio'],name=r.name,i=i+1,j=j+1,kind=kind,k=k,prefix=pre,text=' '.join(r.words[i:a+1]),hit=int(match),same=int(len(seq)==2 and seq[0]==seq[1]),idx=tuple(slots[v]for v in idx)))
 return out,pool
def main():
 rng=np.random.default_rng(388801);total=[];all_=[];N=10000
 for tag,ed,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  out,pool=parse(ed,join)
  all_.extend(dict(book=tag,**v)for v in out)
  m={}
  for p in sorted(set(t['p']for t in out)):
   v=np.array([1 if w=='dy'else 2 if w=='chey'else 0 for w in pool[p]],np.int8)
   m[p]=rng.permuted(np.tile(v,(N,1)),axis=1)
  for main in ('M','rest'):
   for fam in ('d','other'):
    for kind in ('next','link','unit'):
     for k in (1,2):
      a=[t for t in out if (t['q']=='M')==(main=='M')and (t['prefix']=='d')==(fam=='d')and t['kind']==kind and t['k']==k]
      hits=sum(t['hit']for t in a);avg=p=''
      if kind!='next' and a:
       z=np.zeros(N,int)
       for t in a:
        if -1 not in t['idx']:z+=np.all(m[t['p']][:,list(t['idx'])]==(1 if kind=='link'else 2),axis=1)
       avg=round(z.mean(),6);p=round((1+sum(z>=hits))/(N+1),6)
      total.append(dict(book=tag,region=main,stem=fam,kind=kind,first=k+1,n=len(a),hits=hits,same=sum(t['same']for t in a),expectation=avg,p=p))
 write(U/'analogues.tsv',all_);write(U/'generalize.tsv',total)
if __name__=='__main__':main()
