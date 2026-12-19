from sim import *
def drawpool():
 with open(P.parent/'vectors/sources.tsv') as f:pages={r['page'] for r in csv.DictReader(f,delimiter='\t') if r['quire']=='T'}
 a=dict(np.load(P.parent/'states/lines.npz'));p=[]
 for i,l in enumerate(a['lens']):
  if a['split'][i]==2 or a['pages'][i] not in pages:continue
  for w in np.split(a['X'][i,:l],np.flatnonzero(np.diff(a['W'][i,:l]))+1):
   if min(w)>1:p.append(bytes(w.astype('uint8')))
 return p
poolT=drawpool()
lengths=[len(w) for p in target for r in p for w in r if w]
def generate_matched(t):
 name,i=t;rng=random.Random(16900+i)
 if name=='iidT':stream=rng.choices(poolT,k=N)
 else:
  by=defaultdict(list)
  if name=='tableLen':
   # Condition on lengths by sampling a large bank of complete table outputs
   for s in bank:by[len(s)].append(s)
  else:
   for s in (src if name=='iidLen' else poolT):by[len(s)].append(s)
  stream=[rng.choice(by[k]) for k in lengths]
 return [name,i,*evaluate(inject(stream))]
if __name__=='__main__':
 from multiprocessing import Pool
 print(len(poolT),set(lengths)-set(map(len,poolT)))
 bank=[s for i in range(100) for s in generate('table',0,28100+i,False)]
 with Pool(5) as pool:rows=pool.map(generate_matched,[(m,i) for m in ('iidT','iidLen','iidTLen','tableLen') for i in range(90)])
 save('matched','model run '+' '.join(fields),rows)
