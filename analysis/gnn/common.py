"""Data definitions shared by training and evaluation."""
from pathlib import Path
import csv, re, random
import numpy as np
D=Path(__file__).resolve().parent
BASE=D.parents[1]
OUT=D/'out'
DATA=D.parent/'experts/data'
GRAPH=D.parent/'lingraph/out'
EDS=['ZL','IT']
ABC='oeaydiklrtnqshcpfmg'
SEEDS=[173,521,937,1103,2027]
VARIANTS=['plain','seq','sim','full','permuted']
def read(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def write(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)
def words():
    return [r['label'] for r in read(GRAPH/'nodes.tsv')]
def leaf(key):return re.match(r'f\d+',key).group()
def samples(ed,part):
    ix={w:i for i,w in enumerate(words())}
    for r in read(DATA/f'{ed}_{part}_gold.tsv'):
        ws=r['words'].split()
        for j,(a,b,c) in enumerate(zip(ws[:-1],ws[1:],r['cuts'],strict=True)):
            if a in ix and b in ix:
                yield dict(id=r['id'],leaf=leaf(r['id']),pos=j+1,src=ix[a],dst=ix[b],cut=c)
def counts(obs):
    n=len(words())
    mat=np.zeros((n,n),dtype=np.int64)
    for r in obs:mat[r['src'],r['dst']]+=1
    return mat
def folds(ed):
    obs=list(samples(ed,'train'))
    leaves=sorted(set(r['leaf'] for r in obs))
    random.Random(314159).shuffle(leaves)
    assignment={k:i%5 for i,k in enumerate(leaves)}
    parts=np.stack([counts(r for r in obs if assignment[r['leaf']]==j) for j in range(5)])
    return parts,assignment
def edges():
    ix={w:i for i,w in enumerate(words())}
    g=np.zeros((len(ix),len(ix)))
    for r in read(GRAPH/'similar.tsv'):
        i,j=ix[r['source']],ix[r['target']]
        g[i,j]=g[j,i]=float(r['mean'])
    assert (g>0).sum()==426 and np.allclose(g,g.T)
    return g
def features():
    W=words(); a=ABC+'-'
    v=np.array([[a.index(c) for c in w[:2]+w[-2:][::-1]] for w in W])
    return np.column_stack((np.eye(len(a))[v].reshape(len(W),-1),
                 [[w.count(c)/len(w) for c in ABC] for w in W],[len(w)/8 for w in W]))
