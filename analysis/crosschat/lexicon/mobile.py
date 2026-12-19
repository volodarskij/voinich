from repeat import *
pairs=defaultdict(list)
for i in S[2]:pairs[W[i],W[i+1]].append(L[i][2])
out=[]
for (x,my),left in pairs.items():
    for k in range(1,len(my)):
        m,y=my[:k],my[k:]
        if (x+m,y) not in pairs:continue
        right=pairs[x+m,y]
        if not any(a.split('.')[0]!=b.split('.')[0] for a in left for b in right):continue
        out.append(dict(m=m,x=x,y=y,left=','.join(left),right=','.join(right)))
write(D/'mobile.tsv',out)
print(Counter(r['m'] for r in out).most_common(25))
