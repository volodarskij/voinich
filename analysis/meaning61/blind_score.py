import json,csv,math
P=json.load(open('blind/predictions.json'))
Z={r['id']:r for r in P}
A=json.load(open('truth.json'))
assert len(A)==len(Z)==len(P)==16
with open('blind_scores.tsv','w') as f:
 w=csv.writer(f,delimiter='\t')
 w.writerow('book type signal linked hits pBonferroni'.split())
 for a in A:
  p=Z[a['id']];assert len(p['bits'])==28 and set(p['bits'])<={0,1}
  n=sum(x==y for x,y in zip(p['bits'],a['bits']))
  w.writerow([a['id'],a['method'],int(a['linked']),int(p['linked']),n,min(1,16*sum(math.comb(28,i) for i in range(n,29))/2**28)])
