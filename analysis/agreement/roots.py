from decode import *
ix={s:i for i,s in enumerate(signs)}
cuts={}
with open(P.parent/'word114/selected.tsv') as f:
 for r in csv.DictReader(f,delimiter='\t'):cuts[r['side'],tuple(ix[t] for t in r['piece'].split('.'))]=int(r['maxSupport'])
def strip(w):
 opts=[]
 for k in range(1,min(3,len(w)-2)+1):
  for side,p,root in [('prefix',w[:k],w[k:]),('suffix',w[-k:],w[:-k])]:
   if (side,p) in cuts:opts.append((cuts[side,p],k,root,side))
 if not opts:return w,0,'-'
 _,k,z,side=max(opts)
 return z,k,side
def root(w):return strip(w)[0]
def H(v):
 x=np.bincount(v);p=x[x>0]/len(v);return -(p*np.log2(p)).sum()
def entropy_experiment():
 rows=[];vocab=sorted({w for i in np.where(split==2)[0] for w in S[i] if w})
 raw={w:i for i,w in enumerate(vocab)}
 stream=[];left=[];right=[]
 for i in np.where(split==2)[0]:
  ws=S[i];rows.append([names[i],render(ws),render(list(map(root,ws)))])
  stream.extend(raw[w] for w in ws if w)
  for u,v in zip(ws,ws[1:]):
   if u and v:left.append(raw[u]);right.append(raw[v])
 save('sequences','line words roots',rows)
 def stats(forms):
  dic={};j=np.array([dic.setdefault(w,len(dic)) for w in forms])
  x=j[stream];u=np.array([w[-1] for w in forms])[left];v=np.array([w[0] for w in forms])[right]
  lengths=np.array([len(w) for w in forms])[stream]
  return [len(dic),lengths.mean(),H(x),H(u)+H(v)-H(D*u+v)]
 base=stats(vocab);actual=stats([root(w) for w in vocab])
 assert actual[0]==729
 rng=np.random.default_rng(114);rule=[strip(w)[1:] for w in vocab]
 groups=[np.flatnonzero(np.array(list(map(len,vocab)))==l) for l in set(map(len,vocab))]
 random=[]
 for _ in range(1999):
  m=np.arange(len(vocab))
  for g in groups:m[g]=rng.permutation(g)
  r=[]
  for w,i in zip(vocab,m):
   k,side=rule[i];r.append(w[k:] if side=='prefix' else w[:len(w)-k])
  random.append(stats(r))
 save('entropy','metric original stripped controlMean lower upper',([key,u,v,np.mean(z),*np.percentile(z,[2.5,97.5])] for key,u,v,z in zip(['types','length','wordEntropy','edgeMI'],base,actual,np.array(random).T)))
def recover():
 table=defaultdict(list)
 for i,w in enumerate(V):table[root(w)].append(i)
 out=[];examples=[]
 for key,A in models.items():
  fn=decoder(A,lambda z:table.get(z,[]))
  for n in [1,2,3]:
   obs=[]
   for i,j,l,a,r in cases(n):
    z=tuple(map(root,a));truth=tuple(index.get(w,-1) for w in a)
    cand=fn(l[-1],z,r[0]);covered=min(truth)>=0;ambiguous=covered and any(len(table[w])>1 for w in z)
    hit=int(bool(cand) and cand[0]==truth)
    obs.append([hit,truth in cand,covered,ambiguous,hit*ambiguous])
    if n==2 and key=='compact':
     examples.append([names[i],j+1,render(z),render(a),render([V[h] for h in cand[0]]) if cand else '-',hit,int(ambiguous)])
   out.append([key,n,len(obs),*np.array(obs).sum(0)])
 save('visible','model hidden n hits top5 covered ambiguous ambiguousHits',out)
 save('visibleExamples','line start roots true guess hit ambiguous',examples)
if __name__=='__main__':entropy_experiment();recover()
