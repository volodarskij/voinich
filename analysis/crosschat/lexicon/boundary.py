from lex import *
def match(xs,val):
 if not xs:yield 0;return
 for i in range(1,len(xs)):
  for d in match(xs[1:i]+xs[i+1:],val):
   yield d+(val[xs[0]]-val[xs[i]])**2
def run(ed,q,exclude):
 pages=defaultdict(list)
 for r in read(ed):
  if r.kind!='P0' or r.q!=q or not re.fullmatch('f[0-9]+[rv]',r.p):continue
  vs=[]
  for w in r.words:
   if not w:continue
   for j,e in enumerate(['ain','aiin']):
    if w.endswith(e) and (not exclude or w[:-len(e)] not in ('','d')):vs.append(j)
  pages[r.p].append((r.start,vs))
 seq={p:sum([v for _,v in rows],[]) for p,rows in pages.items()}
 sheets=defaultdict(list);val={};out=[]
 for p in pages:
  l=p[:-1]
  if p[-1]!='r' or l+'v' not in pages:continue
  x,y=seq[p],seq[l+'v'];b=fol(p)['bifolio']
  sheets[b].append(l);val[l]=np.mean(x+y)
  out.append(dict(sheet=b,leaf=l,r=sum(x),nr=len(x),v=sum(y),nv=len(y),share=val[l]))
 write(D/f'{ed}_{q}_{exclude}_boundary.tsv',out)
 pairs=[v for v in sheets.values() if len(v)==2]
 obs=sum((val[i]-val[j])**2 for i,j in pairs)
 null=np.array(list(match(sum(pairs,[]),val)))
 print(ed,q,exclude,'pairs',pairs,'rank',sum(null<=obs+1e-10),len(null),'rms',round(np.sqrt(obs/len(pairs)),3),round(np.sqrt(null.mean()/len(pairs)),3))
 for n in [8,4,12]:
  dif=[];edges=defaultdict(list)
  for p,rows in pages.items():
   a=seq[p];idx=0;z=defaultdict(list)
   for start,vs in rows:
    if n<=idx<=len(a)-n:z[start].append(abs(sum(a[idx-n:idx])-sum(a[idx:idx+n]))/n)
    idx+=len(vs)
   if z[True] and z[False]:dif.append([np.mean(z[True]),np.mean(z[False])])
   nxt=p[:-1]+'v' if p[-1]=='r' else 'f'+str(int(p[1:-1])+1)+'r'
   if len(a)>=n and len(seq.get(nxt,[]))>=n:edges[p[-1]].append(abs(sum(a[-n:])-sum(seq[nxt][:n]))/n)
  d=np.array(dif).reshape(-1,2)
  print(n,len(d),np.mean(d,axis=0).round(3),sum(d[:,0]>d[:,1]),[(k,len(v),round(float(np.mean(v)),3)) for k,v in edges.items()])
for ed in ['ZL','IT']:
 for q in 'MT':
  for ex in [0,1]:run(ed,q,ex)
