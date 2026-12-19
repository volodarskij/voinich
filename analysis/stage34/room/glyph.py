import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent))
from source import *
import numpy as np
D=load('ZL_words.tsv')
DI=load('IT_words.tsv')
it={a['id']:a['tail'] for a in DI if a['role'] in ('line','end')}
by=defaultdict(list)
for a in D:
 if a['role'] in ('line','end'):by[a['p']].append(a)
Q=[]
for p,R in by.items():
 d=fol(p)
 w={a[0]:j for j,a in enumerate(d['words'])}
 glyphs=defaultdict(list)
 for g in d['glyphs']:glyphs[g[0]].append(g)
 for a in R:
  i=w.get(a['id']+'.w'+str(a['index']))
  if i==None or not glyphs[i]:continue
  g=glyphs[i][-1]
  if not g[2] or g[1]!=a['tail']:continue
  s=float(a['scale'])
  xx=g[2][0]
  neigh=sorted([z for z in R if z['role']=='line' and z['id']!=a['id'] and bool(z['box'])],key=lambda z:abs(int(z['id'].split('.')[1])-int(a['id'].split('.')[1])))[:8]
  if len(neigh)<5:continue
  import ast
  edge=np.quantile([ast.literal_eval(z['box'])[2] for z in neigh],.9)
  Q.append(dict(id=a['id'],p=p,q=a['q'],ill=a['ill'],clean=a['clean'],role=a['role'],tail=a['tail'],word=a['word'],agree=int(it.get(a['id'])==a['tail']),width=(g[2][2]-xx)/s,globalleft=(float(a['margin'])-xx)/s,localleft=(edge-xx)/s,localright=(edge-g[2][2])/s,tier=g[3]))
write('glyphs.tsv',Q)
def col(k):return np.array([a[k] for a in Q])
id_,p,role,tail,clean,w,globalleft,localleft,localright,agree=map(col,'id p role tail clean width globalleft localleft localright agree'.split())
line=role=='line'
clean=clean=='1'
pen=np.array([a['word'][-2:-1] for a in Q])
prefix=np.array([a['word'][:-1] for a in Q])
for s in 'mgnrlysd':
 m=tail==s
 print(s,m.sum(),*[round(v,3) for v in np.quantile(w[m],[.25,.5,.75])],round(np.median(localleft[m&line]),3))
def diff(g,x,y,z,rng):
 ok=x|y
 ix=np.unique(g[ok],return_inverse=True)[1]
 a=np.bincount(ix,weights=x[ok]); b=np.bincount(ix,weights=y[ok])
 keep=(a*b)>0
 u=np.bincount(ix,weights=x[ok]*z[ok]); v=np.bincount(ix,weights=y[ok]*z[ok])
 dig=keep[ix]
 cluster=np.unique(p[ok][dig],return_inverse=True)[1]
 A=np.bincount(cluster,weights=((z[ok]*(x[ok]*b[ix]-y[ok]*a[ix]))/(a[ix]+b[ix]))[dig])
 B=np.bincount(cluster,weights=((x[ok]*b[ix])/(a[ix]+b[ix]))[dig])
 if len(A)<2:return
 bs=rng.multinomial(len(A),np.full(len(A),1/len(A)),size=5000)
 lo,hi=np.quantile((bs@A)/(bs@B),[.025,.975])
 return dict(n1=int(a[keep].sum()),n0=int(b[keep].sum()),pages=len(A),diff=round(sum(A)/sum(B),4),lo=round(lo,4),hi=round(hi,4))
rng=np.random.default_rng(2187)
out=[]
for name,m in [('all',line),('agree',line&(agree==1)),('clean',line&clean),('clean_agree',line&clean&(agree==1)),('end',~line),('clean_end',~line&clean)]:
 for s in ('mg','m','g','n','r','l','y','s','d'):
  x=m&np.isin(tail,list(s))
  y=m&~np.isin(tail,list(s+'mg'))
  for key,g in [('page',p),('penult',np.char.add(np.char.add(p,':'),pen)),('prefix',np.char.add(np.char.add(p,':'),prefix))]:
   for a,z in [('globalleft',globalleft),('localleft',localleft),('localright',localright),('width',w)]:
    valid=np.isfinite(z)
    row=diff(g,x&valid,y&valid,z,rng)
    if row:out.append(dict(group=name,s=s,stratum=key,measure=a,**row))
write('glyph_diffs.tsv',out)
for a in out:
 if a['group'] not in ('all','clean','clean_agree'):continue
 if a['measure']!='localleft' or a['s'] not in ('mg','m','g'):continue
 print(*a.values())
