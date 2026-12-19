from repeat import *
for ed,j in [(None,False),('ZL',False),('ZL',True),('IT',False)]:
    w,l,s,p=corpus(ed,j)
    out=[]
    for n in (1,2,3):
        for i in s[n]:
            seq=w[i:i+n]
            z=re.fullmatch('ol([a-z]{1,3})aiin',''.join(seq))
            if z:out.append(dict(line=l[i][2],text=' '.join(seq),middle=z[1],q=l[i][1]))
    print(ed,j,Counter(r['middle'] for r in out))
    write(D/((ed or 'strict')+('_joined' if j else '')+'_slots.tsv'),out)
