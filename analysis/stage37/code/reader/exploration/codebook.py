from more import *
def infer(v):
 c=Counter(sum(v[0],[])+sum(v[1],[])+sum(v[2],[]))
 n=Counter(x for t,m in c.items()for x in t for i in range(m))
 t=[w for w,m in c.items()if len(w)==len(set(w))==3 and m>=2]
 opts=[]
 for nim in t:
  for ein in t:
   if nim[:2]!=ein[2]+ein[1]:continue
   for von in t:
    if von[2]!=nim[0] or von==ein:continue
    for vnd in t:
     if vnd[:2]!=von[0]+nim[0]:continue
     dec=dict(zip(nim+ein+von+vnd,'nimeinvonvnd'))
     if len(dec)!=7:continue
     uon=next((x for x in t if x[0]not in dec and x[1:]==von[1:]),'')
     s=3*c[nim]+3*c[ein]+c[von]+2*c[vnd]+c[uon]+.25*(n[nim[0]]+n[ein[0]])-.3*(n[von[0]]+n[nim[2]])
     if uon:dec[uon[0]]='u'
     opts.append((s,dec))
 return max(opts,key=lambda x:x[0])[1] if opts else {}
def repl(t,d):return ''.join(d.get(x,x.upper())for x in t)
if __name__=='__main__':
 for b,r in sorted(books.items(),key=lambda x:classify(x[1])):
  if classify(r)=='u':continue
  v=normalize(r)
  d=infer(v)
  print(classify(r),b,''.join(d.values()),' '.join(repl(t,d) if t in d else t for t,c in Counter(sum(v[0],[])).most_common(4)), ' '.join(repl(t,d)for t in v[0][0]))
