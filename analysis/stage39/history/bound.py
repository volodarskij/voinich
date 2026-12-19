from corpus import *
def bound(id,rows,key,wrap=False,stem=False):
 stats={x:Counter()for x in ('R','L','either')};n=0
 for p,s in segments(rows,wrap):
  for j,(w,l,i)in enumerate(s):
   if key.get(w)not in (2,3):continue
   seen=set()
   for k,d in [(1,'R'),(-1,'L')]:
    if not 0<=j+k<len(s):continue
    x=s[j+k][0]
    if x in key:continue
    if stem:x=x[:2]
    stats[d][x]+=1;seen.add(x)
   if seen:stats['either'].update(sorted(seen));n+=1
 for d,c in stats.items():
  rank=sorted(c,key=lambda k:(-c[k],k))
  def total(m):return min(sum(c[k] for k in rank[:m]),n)
  out=dict(book=id,wrap=int(wrap),stem=int(stem),side=d,n=n,neighbors=sum(c.values()),types=len(c))
  for m in (1,3,5,10):out['k'+str(m)]=total(m)
  out['minimum_half']=next((k for k in range(1,len(c)+1)if total(k)*2>=n),'-')
  out['top10']=' '.join(f'{x}={c[x]}'for x in rank[:10])
  yield out
def inline(id,rows):
 g=defaultdict(Counter)
 for p,l,words in rows:
  for w in words:
   m=re.fullmatch('(.*)a(ii?)n',w)
   if m:g[m[1]][1+len(m[2])]+=1
 for x,c in sorted(g.items(),key=lambda t:(-sum(t[1].values()),t[0])):
  yield dict(book=id,prefix=x or '_',n=c[2]+c[3],two=c[2],three=c[3])
def main():
 records=[];inside=[]
 for id in (*PILOT,'k1','so1','wo11','n1','ka3'):
  records.extend(bound(id,tei(id),NUM))
 for b in ['ZL','IT']:
  for k,kw in [('all',{}),('M',dict(only='M')),('T',dict(only='T')),('noM',dict(exclude='M')),('join',dict(join=True))]:
   id=b+'_'+k;rows=list(ms(b,**kw));inside+=list(inline(id,rows))
   for wrap,stem in [(False,False),(True,False),(False,True)]:
    records.extend(bound(id,rows,fam(),wrap,stem))
 write(D/'upper.tsv',records);write(D/'prefix.tsv',inside)
if __name__=='__main__':main()
