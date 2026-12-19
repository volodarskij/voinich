from layout import *
import random
F=B/'flourish'
def collect():
 rows=defaultdict(list)
 for r in read():
  if r.q!='M' and r.kind in ('P0','P1') and r.start and r.words[0].startswith(('pch','psh')):rows[r.p].append(r)
 cases=[];pairs=[]
 for p,ls in rows.items():
  f=fol(p)
  if not f:continue
  by={r.name:r for r in ls}
  g=defaultdict(list)
  for t in f['glyphs']:g[t[0]].append(t)
  cand=defaultdict(dict)
  for i,w in enumerate(f['words']):
   name,idx=w[0].rsplit('.w',1)
   if name not in by:continue
   r=by[name];k=int(idx)-1
   if not(0<=k<len(r.words) and r.words[k] and w[3]==r.words[k]==''.join(t[1] for t in g[i]) and f['lines'][w[1]][0]==name):continue
   for j,(l,t) in enumerate(zip(g[i],g[i][1:])):
    if l[1]!='p' or t[1]!=r.words[0][1:3] or not(l[2] and t[2]):continue
    if not k and j:continue
    kind='lead' if not k else 'word' if not j else 'inside'
    if kind in cand[name]:continue
    x=t[2][0]-81;y=l[2][1]-22
    h=t[2][3]+32-y;wth=221
    if h<60 or x<0 or y<0 or x+wth>f['width'] or y+h>f['height']:continue
    cand[name][kind]=dict(page=p,q=r.q,hand=r.hand,line=name,kind=kind,id=w[0],word=w[3],g=j+1,glyph=t[1],box=l[3],following=t[3],link=url(p,f'{x},{y},{wth},{h}'))
  for n,m in cand.items():
   if 'lead' not in m or len(m)<2:continue
   cases+=list(m.values())
 rng=random.Random(361278)
 rng.shuffle(cases)
 for j,t in enumerate(cases):t['sample']=f'V{j+1:03d}'
 write(F/'key.tsv',cases)
 print(Counter((a['q'],a['kind'])for a in cases),len(cases),flush=True)
 fetch([('flourish/in/'+a['sample'],a['link']) for a in cases],'flourish/sources.tsv')
if __name__=='__main__':collect()
