from iv import B,read
import random
D=B/'transfer'
a=[(r.name,' '.join(w or '-' for w in r.words[1:])) for r in read() if r.p in ('f106r','f106v','f107r','f107v') and r.kind=='P0']
random.Random(129103).shuffle(a)
with (D/'trial/sample.tsv').open('w') as s,(D/'index.tsv').open('w') as idx:
    print('id\tbody',file=s)
    print('id\tloc',file=idx)
    for i,(name,body) in enumerate(a):
        print(i,body,sep='\t',file=s)
        print(i,name,sep='\t',file=idx)
