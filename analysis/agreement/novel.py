from decode import *
pairs=Counter((w,r) for w,l,r,*_ in tr if r)
f=list(csv.DictReader(open(P/'predictions.tsv'),delimiter='\t'))
a=[r for r in f if r['model']=='compact' and r['hidden']=='2' and r['lengthKnown']=='1']
out=[]
for r,t in zip(a,cases(2)):
 assert r['actual']==render(t[3])
 out.append([r['line'],r['start'],r['actual'],pairs[t[3]],r['covered'],r['exact'],r['top5']])
save('novel','line start pair trainOccurrences covered exact top5',out)
print(Counter((k[3]>0,k[4],k[5]) for k in out))
