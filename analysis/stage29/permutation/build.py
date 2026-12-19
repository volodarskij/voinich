from pathlib import Path
from collections import Counter
from itertools import combinations
import csv,random,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from iv import B,read
D=B/'permutation'
def slots(book):
    for r in read(book):
        if r.lang not in ('A','B') or r.kind!='P0' or '<->' in r.raw or '<~>' in r.raw:continue
        w=r.words
        # Redact both edges of every comma to keep the supplied input self-contained.
        ok=[w[i] if ',' not in r.cuts[max(0,i-1):i+1] and w[i] and w.count(w[i])==1 else '-' for i in range(len(w))]
        valid=[i for i in range(1,len(w)-1) if r.cuts[i-1:i+1]==['.','.'] and ok[i]!='-']
        for i,j in combinations(valid,2):
            if len(w[i])==len(w[j]) and w[i][:2]==w[j][:2] and w[i][-2:]==w[j][-2:]:
                yield r,i,j,ok
                break
def render():
    generator=random.Random(202629)
    text='TURN THE PAGE AT SUNSET'
    msg=''.join(f'{ord(x)-64 if x!=" " else 0:05b}' for x in text)
    rows=list(slots('ZL'))
    assert len(msg)==len(rows)
    rand=''.join(str(generator.randrange(2)) for _ in rows)
    data=[('signal',msg),('noise',rand),('original',None)]
    generator.shuffle(data)
    key=[]
    for name,(label,bits) in zip('abc',data):
        n=0
        with (D/f'public/{name}.tsv').open('w') as fh:
            for k,(r,i,j,a) in enumerate(rows):
                v=a[:]
                w=r.words[:]
                if bits and (w[i]>w[j])!=bool(int(bits[k])):
                    n+=1
                    v[i],v[j]=v[j],v[i]
                    w[i],w[j]=w[j],w[i]
                assert Counter(w)==Counter(r.words)
                assert [(u[:2],u[-2:],len(u)) for u in w]==[(u[:2],u[-2:],len(u)) for u in r.words]
                print(' '.join(v),file=fh)
        key.append(f'{name}\t{label}\t{n}')
    (D/'key.tsv').write_text('id\tvariant\tflips\n'+'\n'.join(key)+'\n')
    with (D/'locations.tsv').open('w') as f:
        print('locus\ti\tj\tw1\tw2',file=f)
        for r,i,j,a in rows:print(r.name,i+1,j+1,a[i],a[j],sep='\t',file=f)
if __name__=='__main__':render()
