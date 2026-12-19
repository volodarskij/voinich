import numpy as np,csv,zipfile,json
from pathlib import Path
from collections import defaultdict,Counter
P=Path(__file__).resolve().parent
def save(name,h,vals):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(vals)
def load():
 src=np.load(P/'lines.npz')
 globals().update({k:src[k] for k in src.files})
if (P/'lines.npz').exists():load()
if __name__=='__main__':
 a=dict(np.load(P.parent/'vectors/corpus.npz'));m=np.load(P.parent/'masked114/masked.npz')
 abc,Y=np.unique(a['C'][:,1],return_inverse=True)
 p=a['pages'];test=a['test'];valpages=set(np.unique(p[~test])[::9])
 lines=[];words=[];pages=[];qpos=np.zeros((len(p),2),int);names=[]
 with zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip') as z:
  loc=m['loc'];signs=m['signs'];sym={c:i for i,c in enumerate(signs)}
  for page in np.unique(p):
   f=json.loads(z.read('data/v1/folio/'+page+'.json'));W=f['words'];g=f['glyphs']
   groups=defaultdict(list);queries=defaultdict(list)
   for i,r in enumerate(g):groups[W[r[0]][1]].append(i)
   for j in np.flatnonzero(p==page):queries[W[g[loc[j,0]][0]][1]].append(j)
   for l,ids in queries.items():
    group=groups[l];s=[sym.get(g[i][1],1) if g[i][3]=='T1' else 1 for i in group]
    for j in ids:
     t=group.index(loc[j,0]);qpos[j]=len(lines),t;assert signs[s[t]]==abc[Y[j]]
    names.append(f['lines'][l][0]);pages.append(page);lines.append(s);words.append([g[i][0] for i in group])
 lens=np.array(list(map(len,lines)));X=np.zeros((len(lines),max(lens)),int);W=np.full_like(X,-1)
 for i,(l,w) in enumerate(zip(lines,words)):X[i,:len(l)]=l;W[i,:len(w)]=w
 split=np.array([2 if page in set(p[test]) else int(page in valpages) for page in pages])
 cols=np.array([sym[c] for c in abc]);assert np.array_equal(test,split[qpos[:,0]]==2)
 np.savez_compressed(P/'lines.npz',X=X,W=W,lens=lens,split=split,qpos=qpos,Y=Y,abc=abc,cols=cols,signs=signs,names=names,pages=pages)
 for v in range(3):print(v,(split==v).sum(),lens[split==v].sum(),(split[qpos[:,0]]==v).sum(),max(lens[split==v]))
