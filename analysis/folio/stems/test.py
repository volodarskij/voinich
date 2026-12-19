from pathlib import Path
import numpy as np,sys,re,itertools
from collections import Counter,defaultdict
from functools import lru_cache
D=Path(__file__).resolve().parent
A=D.parents[1]
sys.path.insert(0,str(A/'stage39'))
from source import read,write,load,FILES
T=A/'stage38/theme'
@lru_cache(None)
def units(w):return tuple(re.findall('ckh|cth|cph|cfh|ch|sh|.',w))
def splits(w):
 u=units(w)
 for i in range(min(3,len(u)-2)+1):
  yield ''.join(u[:len(u)-i]),''.join(u[len(u)-i:])
def train(rows):
 paradigms=defaultdict(set)
 for w in set(w for r in rows for w in r.words if w):
  for root,end in splits(w):paradigms[root].add(end)
 supports=Counter(e for ends in paradigms.values() if len(ends)>=3 for e in ends)
 good={e for e,n in supports.items() if n>=25}
 def stem(w):
  opts=[s for s,e in splits(w) if e in good and len(paradigms.get(s,set())&good)>=3]
  return opts[-1] if opts else w
 return stem,supports,good
def evaluate(book):
 R=read(book);P=[r for r in R if r.kind=='P0']
 stem,support,good=train([r for r in P if r.q not in 'OS'])
 write(D/(book+'-suffix.tsv'),[dict(end=e or '_',support=n) for e,n in support.most_common() if e in good])
 ann=[{r['locus']:r for r in load(A/'stage30'/('annot_'+c+'.tsv'))} for c in 'ab']
 labels=[]
 for r in R:
  if r.kind not in ('Lf','Lc') or r.q not in 'OS' or not all(r.words) or not all(r.name in a for a in ann):continue
  a,b=[d[r.name] for d in ann]
  if a['kind']!=b['kind'] or a['kind']=='X' or a['row']!=b['row']:continue
  w=''.join(r.words)
  labels.append(dict(id=r.name,q=r.q,block=r.p+'.'+a['row'],kind=a['kind'],text=w,stem=stem(w)))
 write(D/(book+'-labels.tsv'),labels)
 print(book,'labels',len(labels),sum(r['text']!=r['stem'] for r in labels),Counter(r['q'] for r in labels))
 items=load(T/'list.tsv')
 ann=[{r['id']:r for r in load(T/c/'labels.tsv')} for c in ('observer','second')]
 pages=defaultdict(list)
 for r in P:pages[r.p].extend(filter(bool,r.words))
 out=[];rng=np.random.default_rng(582)
 def test(task,rows,y,features):
  q=np.array([r['q'] for r in rows]);y=np.array(y,float)
  groups=defaultdict(list)
  for i,r in enumerate(rows):groups[r['block']].append(i)
  usable=[g for g in groups.values() if np.ptp(y[g])>0]
  if not usable:return
  Y=np.zeros((len(y),5000))
  for g in usable:
   v=y[g]-y[g].mean()
   Y[g,0]=v;Y[g,1:]=rng.permuted(np.broadcast_to(v,(4999,len(g))),axis=1).T
  pairs=[[(i,j) for i in g for j in g if y[i]>y[j]] for g in usable]
  for mode in ('text','stem','suffix'):
   K=np.zeros((len(y),len(y)))
   for group in set(q):
    sets=features(group,mode)
    keys={k:i for i,k in enumerate(sorted(set.union(*sets)))}
    X=np.zeros((len(y),len(keys)))
    for i,ss in enumerate(sets):
     for k in ss:X[i,keys[k]]=1/len(ss)**.5
    K[q==group]=X[q==group]@X.T
   K[q[:,None]==q]=0
   pred=K@Y
   score=(pred*Y).sum(0)
   hit=[];tie=[]
   for ps in pairs:
    d=np.array([pred[i,0]-pred[j,0] for i,j in ps])
    hit.append(np.mean((d>1e-10)+.5*(abs(d)<=1e-10)));tie.append(np.mean(abs(d)<=1e-10))
   out.append(dict(task=task,model=mode,blocks=len(pairs),pairs=sum(map(len,pairs)),accuracy=np.mean(hit),ties=np.mean(tie),p=np.mean(score>=score[0]-1e-9)))
 def feat(w,s,mode):return w if mode=='text' else s if mode=='stem' else w[len(s):] or '_'
 for cat in ['J','R','M','L']:
  test('label_'+cat,labels,[r['kind']==cat for r in labels],lambda q,m:[{feat(r['text'],r['stem'],m)} for r in labels])
 models={q:train([r for r in P if r.q!=q])[0] for q in sorted(set(r['q'] for r in items))}
 feats={}
 mapping=[]
 for q,fn in models.items():
  for r in items:
   p=r['p']
   if q==r['q']:
    for w in sorted(set(pages[p])):mapping.append(dict(page=p,word=w,stem=fn(w),suffix=w[len(fn(w)):]))
   for m in ['text','stem','suffix']:feats[q,p,m]={feat(w,fn(w),m) for w in pages[p]}
 write(D/(book+'-pages.tsv'),mapping)
 for cat in ['heads','blue','red','sides','root']:
  rows=[];y=[]
  for r in items:
   a,b=[d[r['id']][cat] for d in ann]
   if a!=b or not a.isdigit():continue
   rows.append(dict(r,block=r['sheet']));y.append(int(a))
  test(cat,rows,y,lambda q,m:[feats[q,r['p'],m] for r in rows])
 for r in out:r['p_bonf']=min(1,r['p']*len(out))
 write(D/(book+'-results.tsv'),out)
 items2=[dict(r,q=r["sheet"][0]) for r in load(T/"forecast.tsv") if r["book"]=="ZL" and r["f"]=="heads"]
 outside={r["id"]:r for r in load(T/"outside/labels.tsv")}
 forbidden={r["q"] for r in items2}
 stem2=train([r for r in P if r.q not in forbidden])[0]
 outside_out=[]
 for cat in ["root","heads"]:
  for mode in ["stem","text"]:
   def vector(r):return {feat(w,stem2(w),mode) for w in pages[r["p"]]}
   weights=Counter()
   for sheet in set(r["sheet"] for r in items):
    subset=[r for r in items if r["sheet"]==sheet and ann[0][r["id"]][cat].isdigit() and ann[0][r["id"]][cat]==ann[1][r["id"]][cat]]
    if not subset:continue
    y=np.array([int(ann[0][r["id"]][cat]) for r in subset])
    for r,v in zip(subset,y-y.mean()):
     a=vector(r)
     for w in a:weights[w]+=v/len(a)**.5
   hits=[]
   for sheet in sorted({r["sheet"] for r in items2}):
    z=[]
    for r in items2:
     if r["sheet"]!=sheet or not outside[r["id"]][cat].isdigit():continue
     a=vector(r);score=sum(weights[w] for w in sorted(a))/len(a)**.5
     z.append((int(outside[r["id"]][cat]),score))
     outside_out.append(dict(task=cat,model=mode,page=r["p"],sheet=sheet,actual=z[-1][0],score=score))
    h=[.5+.5*np.sign(x-y) for i,x in z for j,y in z if i>j]
    if h:hits.append(np.mean(h))
   print(book,cat,mode,len(hits),np.mean(hits),hits)
 write(D/(book+"-outside.tsv"),outside_out)
for b in FILES:evaluate(b)
