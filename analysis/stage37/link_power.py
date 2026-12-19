from links import *
from multiprocessing import Pool
from statistics import mean

g=load(B/'refs/image_pairs.tsv')
src=sorted({t['pharma']for t in g})
tar=sorted({t['herbal']for t in g})
pages=texts('ZL',False)
herbs={h:index(pages[h])for h in tar}
for p in src:fol(p) # Populate the shared cache before forking.
def spans(p,k):
 return [(i,j)for i,ls in enumerate(pages[p])for j in range(len(ls)-k+1) if all(w for w,_ in ls[j:j+k])]
windows={(p,n):spans(p,n)for p in src+tar for n in (2,4)}
def data(spec):
 n,rate,seed=spec
 rng=random.Random(seed)
 new=pages.copy()
 for p in src:new[p]=[ls.copy()for ls in pages[p]]
 filled=defaultdict(set);count=0
 for t in rng.sample(g,len(g)):
  if rng.random()>=rate:continue
  p,h=t['pharma'],t['herbal']
  i,j=rng.choice(windows[h,n])
  keep=[(l,r)for l,r in windows[p,n]if not any((l,r+k)in filled[p]for k in range(n))]
  l,r=rng.choice(keep)
  filled[p].update((l,r+k)for k in range(n))
  new[p][l][r:r+n]=pages[h][i][j:j+n]
  count+=1
 freq=Counter(w for rows in new.values()for w in flatten(rows));vec=features(new)
 mp={p:vec(new[p])[0]for p in src+tar};met={}
 for p in src:
  a=index(new[p])
  for h in tar:
   b=herbs[h]
   win=max(((1/freq[w]+1/freq[v])/(a[w,v][0]+b[x,y][0]) for w,v in a if w in mp[h] and v in mp[h]for x,y in ((w,v),(v,w))if (x,y) in b),default=0.)
   met[p,h]=([win,cos(mp[p],mp[h])],None)
 res=sg(g,met,src,'positive',seed+1342,3999)
 out=[]
 for method in ('rare','word'):
  u={z['q']:z for z in res if z['method']==method};z=u['all']
  hit=z['score']>.6 and z['p']<.0125
  out.append(dict(n=n,rate=rate,method=method,seed=seed,insertions=count,O=u['O']['score'],S=u['S']['score'],score=z['score'],p=z['p'],hit=int(hit),both=int(hit and min(u['O']['score'],u['S']['score'])>.5)))
 return out
if __name__=='__main__':
 rr=[(n,t,376170+x) for n in [2,4]for t in [.5,1]for x in range(100)]
 with Pool(5)as pool:res=sum(pool.map(data,rr),[])
 write(D/'injections.tsv',res);out=[]
 for n,t,m in sorted(set((r['n'],r['rate'],r['method'])for r in res)):
  rows=[r for r in res if (r['n'],r['rate'],r['method'])==(n,t,m)]
  out.append(dict(n=n,rate=t,method=m,reps=len(rows),**{s:round(mean(z[s] for z in rows),6)for s in ('insertions','O','S','score','hit','both')}))
 print(out);write(D/'power.tsv',out)
