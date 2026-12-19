"""One positive control with known, deliberately repeated, nonce units."""
import random
from prepare import D,write
def build():
    rng=random.Random(437189)
    lex=[]
    while len(lex)<72:
        w=''.join(rng.choices('oeaydiklrtnqshcpfmg',k=rng.randint(3,6)))
        if w not in lex:lex.append(w)
    for group,n in [('train',550),('test',192)]:
        answers=[];data=[]
        for i in range(n):
            key=f'f{1+i%12}r.{i+1}'
            units=rng.choices(lex,k=rng.randint(6,13))
            data.append(dict(id=key,text=''.join(units)))
            answers.append(dict(id=key,words=' '.join(units),cuts='.'*(len(units)-1)))
        write(D/f'data/toy_{group}.tsv',data)
        if group=='test':write(D/'data/toy_gold.tsv',answers)
if __name__=='__main__':build()
