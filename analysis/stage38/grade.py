from source import *
from math import log2
U=B/'blind'
def stat(pairs):
 c=Counter(pairs);n=len(pairs)
 x=Counter(a for a,b in pairs);y=Counter(b for a,b in pairs)
 cor=c[0,0]+c[1,1]
 info=sum(k/n*log2(k*n/x[a]/y[b])for (a,b),k in c.items())
 return dict(n=n,ones=x[1],correct=cor,accuracy=round(cor/n,6),balanced=round(sum(c[a,a]/x[a]for a in x)/len(x),6)if len(x)==2 else '',bits=round(info,6),fn=c[1,0],fp=c[0,1])
def rule(rows,key):
 t=[(int(x[key]),int(x['bit']))for x in rows if x['test']=='0']
 d=Counter(b for a,b in t)
 def rank(r):
  sign,cut=r
  return sum((b==int(sign*a>=cut))/d[b]for a,b in t)
 return max([(s,k)for s in(1,-1) for k in sorted({s*a for a,b in t})],key=rank)
def main():
 bybook=defaultdict(list)
 for r in load(U/'key.tsv'):bybook[r['book']].append(r)
 totals=[];individual=[];effort=[]
 for method in ('guesses','solo','words','lines'):
  if method in ('solo','guesses'):
   reports={(t['book'],t['page']):t for t in load(U/'reader'/(method+'.tsv'))}
   assert len(reports)==51*19
  groups=defaultdict(list);counts=defaultdict(Counter)
  for book,rows in bybook.items():
   mode=rows[0]['mode'];pairs=[];flags=set()
   if method in ('words','lines'):s,k=rule(rows,method)
   for r in rows:
    if r['test']=='0'or r['bit']=='?':continue
    if method in ('words','lines'):pred=int(s*int(r[method])>=k);valid=code=''
    else:
     a=reports[book,r['page']];pred=int(a['guess']);valid=int(a['valid']);code=int(a['code'])
    flags.add((valid,code))
    pairs.append((int(r['bit']),pred))
   assert len(flags)==1
   individual.append(dict(method=method,book=book,mode=mode,valid=valid,code=code,**stat(pairs)))
   groups[mode]+=pairs;counts[mode].update(valid=valid or 0,code=code or 0)
   if method=='guesses':
    n=sum(int(r['words'])for r in rows)
    effort.append(dict(book=book,mode=mode,pages=len(rows),lines=sum(int(r['lines'])for r in rows),words=n,marks=sum(bool(r['slot'])for r in rows),hours_2s=round(n/1800,3),hours_5s=round(n/720,3)))
  for m in sorted(groups):totals.append(dict(method=method,mode=m,**counts[m],**stat(groups[m])))
 for f,t in [('grades',totals),('individual',individual),('effort',effort)]:write(U/(f+'.tsv'),t)
if __name__=='__main__':main()
