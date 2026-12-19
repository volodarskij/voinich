from repeat import *
index=defaultdict(list)
for n in [1,2,3,4,5]:
    for i in S[n]:
        for start,size in [(i,n)]:
            seq=tuple(W[start:start+size]);key=''.join(seq)
            if len(key)>=8 and (start,seq) not in index[key]:index[key].append((start,seq))
out=[]
for k,v in index.items():
    for (i,u),(j,w) in combinations(v,2):
        if u==w or L[i][0]==L[j][0]:continue
        cuts=lambda t:set(np.cumsum(list(map(len,t)))[:-1])
        out.append(dict(length=len(k),shared=len(cuts(u)&cuts(w)),a=' '.join(u),b=' '.join(w),l=L[i][2],r=L[j][2],cross=int(L[i][1]!=L[j][1])))
print(len(out),sum(not r['shared'] for r in out))
write(D/'resegment.tsv',sorted(out,key=lambda r:(r['shared'],-r['length'])))
