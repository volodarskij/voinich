from heads import *
def controls():
 rows=[];src,_=recipes()
 for key in ('b4','bs1'):
  for scheme in ('first','rare','noexact','omit10','strict'):
   v=recipes(strict=True)[0] if scheme=='strict' else src
   sub=[r for r in v if r.book==key]
   words=Counter(w for r in sub for w in set(r.head.split()))
   data=[]
   avoid=defaultdict(set)
   for r in sub:
    avoid[r.group].update(r.head.split())
   for r in sub:
    title=r.head;body=r.body
    if scheme=='first':title=title.split()[0]
    if scheme=='rare':title=min(title.split(),key=lambda w:(words[w],-len(w)))
    if scheme=='noexact':body=[' '.join(w for w in line.split() if w not in avoid[r.group])for line in body]
    if scheme=='omit10':body=[' '.join(' '.join(body).split()[10:])]
    data.append(Entry(key,r.group,r.block,r.id,title,body))
   for measure in ['all','rest'] if scheme=='strict' else ['all']:
    t,_,_=assess(data,key,scheme,measure)
    rows.append(t)
 write(C/'controls.tsv',rows)
def audit():
 real={r.id:r for r in voyn()}
 v,_=recipes();source={r.id:r for r in v}
 src={**real,**source}
 groups=defaultdict(list);books=defaultdict(list);modes=defaultdict(Counter)
 a=load(C/'answers.tsv')
 for r in a:
  groups[r['book'],r['group']].append(r);books[r['book']].append(r['entry'])
 rows=[]
 for (book,grp),g in groups.items():
  m=g[0]['mode'];ids=[r['entry']for r in g]
  assert len(g)==len(set(ids))==4
  assert sorted(ids)==sorted(t['source']for t in g)
  repeat=any(books[book].count(x)>1 for x in ids)
  repeated=len(set(r['concept']for r in g))<4
  inhead=0;outside=0;inside=0;unusual=0
  for r in g:
   if m!='noise':assert r['entry']==next(x['source']for x in g if r['target']==x['item'])
   e=src[r['entry']];w=r['concept']
   inhead+=int(w in e.head.split())
   if m=='real':assert e.head=='p'+w
   if m=='damage':
    unusual+=int(not any(len(t)==len(w) and t[0]==w[0] and t[-1]==w[-1] and sum(a!=b for a,b in zip(w,t))==1 for t in e.head.split()))
   inside+=int(w in ' '.join(e.body).split()[:50])
   outside+=int(any(w in ' '.join(src[j].body).split()[:50]for j in ids if j!=e.id))
  row=dict(book=book,group=grp,mode=m,repeat=int(repeat),duplicate=int(repeated),in_title=inhead,own=inside,others=outside,edge=unusual,hits=sum(int(t['correct'])for t in g) if m!='noise' else 0)
  counts=modes[m]
  for k in ('duplicate','in_title','own','others','edge'):counts[k]+=row[k]
  for z,cond in [('unique',not repeat),('none_in_title',not inhead)]:
   if cond:counts[z]+=row['hits'];counts[z+'_n']+=4
  rows.append(row)
 write(C/'audit_groups.tsv',rows)
 write(C/'audit.tsv',[dict(mode=k,**{z:v[z] for z in ['duplicate','in_title','own','others','edge','unique','unique_n','none_in_title','none_in_title_n']})for k,v in sorted(modes.items())])
if __name__=='__main__':audit();controls()
