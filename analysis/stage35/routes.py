from cross import *
def split(r,style):
 if not r:return
 if style=='gap':
  if r.cuts.count('<->')!=1:return
  i=r.cuts.index('<->')+1
 else:
  if len(r.words)<4 or '<' in ''.join(r.cuts):return
  i=len(r.words)//2
  if r.cuts[i-1]!='.':return
 a,b=r.words[:i],r.words[i:]
 if all([a[0],a[-1],b[0],b[-1]]):return a,b
def geometry():
 idx={r.name:r for r in read() if r.kind in ('P0','P1')}
 g={}
 for p in sorted(set(r.p for r in idx.values())):
  ds={w[0]:w[2] for w in fol(p)['words'] if w[2] and w[0].split('.w')[0] in idx}
  if not ds:continue
  scale=np.median([v[2]-v[0] for v in ds.values()])
  for r in [x for x in idx.values() if x.p==p and x.cuts.count('<->')==1]:
   i=r.cuts.index('<->')+1
   u=ds.get(f'{r.name}.w{i}');v=ds.get(f'{r.name}.w{i+1}')
   if u and v:g[r.name]=(u[2],v[0],scale)
 return g
def analyse():
 rows=[];summary=[];g=geometry();shared=set()
 for book in ['ZL','IT']:
  vv,t=train(list(stream(book)))
  idx={(r.p,r.line):r for r in read(book) if r.kind in ('P0','P1')}
  for style in ['gap','fake']:
   used=set();v=[]
   for (p,n),r in idx.items():
    if r.name in used or r.end:continue
    s=idx.get((p,n+1))
    if not s or s.start:continue
    if book=='IT' and (r.name,style) not in shared:continue
    a=split(r,style);b=split(s,style)
    if not a or not b:continue
    overlap=0.
    if style=='gap':
     if r.name not in g or s.name not in g:continue
     x,y,scale=g[r.name];u,z,_=g[s.name]
     overlap=(min(y,z)-max(x,u))/scale
     if overlap<.5:continue
    used.add(s.name);shared.add((r.name,style))
    A,Bb,C,D=a+b
    def val(l,k):return t[r.q][vv[l[-1][-1]],vv[k[0][0]]]
    def delta(A,B,C,D):
     h=val(A,B)+val(B,C)+val(C,D)
     return np.array([val(A,B)+val(C,D)-val(A,D)-val(C,B),h-val(A,C)-val(C,B)-val(B,D)])
    raw=delta(A,Bb,C,D)
    # Center column comparison by its mean under independent permutations of left and right fragments.
    centered=raw-np.mean([delta(i,j,k,l)for i,k in ((A,C),(C,A)) for j,l in ((Bb,D),(D,Bb))],axis=0)
    v.append((r.q,r.name,raw[0],raw[1],centered[1]))
    rows.append(dict(book=book,style=style,R1=r.name,R2=s.name,q=r.q,overlap=round(overlap,3),A=' '.join(A),B=' '.join(Bb),C=' '.join(C),D=' '.join(D),diagonal=round(raw[0],6),column=round(raw[1],6),adjusted=round(centered[1],6)))
   for i,op in enumerate(('diagonal','column','adjusted')):
    win=agg([(q,b,wstat(d[i]))for q,b,*d in v])
    diff=agg([(q,b,d[i])for q,b,*d in v])
    summary.append(dict(book=book,style=style,rival=op,n=len(v),ties=sum(abs(d[i])<1e-10 for q,b,*d in v),q=win[2],acc=win[3],lo=win[4],hi=win[5],bits=diff[3],low=diff[4],high=diff[5]))
 write(W/'blocks.tsv',rows);write(W/'routes.tsv',summary)
if __name__=='__main__':analyse()
