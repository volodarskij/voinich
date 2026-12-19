from repeat import *
for ed,j in [(None,False),('ZL',False),('ZL',True),('IT',False)]:
    w,l,s,p=corpus(ed,j)
    lookup=defaultdict(list)
    for n in (1,2,3):
        for i in s[n]:lookup[tuple(w[i:i+n])].append(l[i][2])
    out=[]
    for key in list(lookup):
        if len(key)!=3:continue
        x,m,y=key
        a,b,c=[lookup.get(t,[]) for t in [(x,m+y),(x+m,y),(x+m+y,)]]
        if sum(map(bool,[a,b,c]))<2:continue
        out.append(dict(x=x,m=m,y=y,free=','.join(lookup[key]),right=','.join(a),left=','.join(b),joined=','.join(c)))
    print(ed,j,len(out),Counter(r['m'] for r in out))
    if out:write(D/((ed or 'strict')+('_joined' if j else '')+'_triplets.tsv'),out)
    print('r aiin',[(k[0],v,lookup.get((k[0],'raiin')),lookup.get((k[0]+'r','aiin')))for k,v in lookup.items() if k[1:]==('r','aiin')])
