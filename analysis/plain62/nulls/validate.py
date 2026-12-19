"""Brute-force tests of fixed-key extension against free-letter canonicalization."""
import transfer as t
import random,itertools
rng=random.Random(5827901)
for _ in range(25):
    seq=''.join(rng.choices('phedkstanrl|',k=25))
    sample=[''.join(rng.choices('demsupaox',k=rng.randint(1,8))) for _ in range(35)]+['deus','ad','x','eme','aox','ox','uox']
    addresses=['.']*len(seq)
    expected={s:0 for s in sample}
    for l,r in itertools.product('aox_',repeat=2):
        if l==r and l!='_':continue
        mapping=t.KEY|{'r':r,'l':l,'|':'|'}
        rendered=''.join(mapping[c] for c in seq).replace('_','')
        for q in expected:
            for i in range(len(q),expected[q],-1):
                if q[:i] in rendered:
                    expected[q]=i;break
    results={k:n for k,n,*_ in t.search({s:s for s in sample},[('test',1,seq,addresses)])}
    assert results==expected
print('25 random transfer cases OK')
