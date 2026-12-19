"""Проверка того, встречается ли одна форма z рядом с одинаковыми словами чаще ожидаемого."""
from collections import defaultdict
import numpy as np
from infer import books, infer

rng = np.random.default_rng(39)
sims = 1000
stats = defaultdict(list)

def features(p,i,j,l,unit):
    words = [(idx,word) for idx,word in enumerate(l) if word!=unit and word.startswith('x')]
    return dict(bag={w for _,w in words}, offset={(x-j,w) for x,w in words},
                page={p}, pos={j}, line={i})

for k, pages in books.items():
    pred, group, best, _ = infer(pages)
    if group not in ('strong','weak'):
        continue
    ix = best['occurrences']
    forms = np.array([int(l[j][1]) for p,i,j,l in ix])
    z = np.vstack([forms, *[rng.permutation(forms) for _ in range(sims)]])
    u,v = np.triu_indices(len(ix),k=1)
    eq = z[:,u]==z[:,v]
    feats = [features(*row,pred['unit']) for row in ix]
    for name in feats[0]:
        weights = [len(feats[x][name] & feats[y][name]) for x,y in zip(u,v)]
        scores = (eq*np.array(weights)).sum(axis=1)
        stats[group,name].append(scores)

print('group,stat,observed,null_mean,upper_tail_p')
for (group,name),vals in sorted(stats.items()):
    sc = np.sum(vals,axis=0)
    print(group,name,sc[0],round(sc[1:].mean(),2),round(np.mean(sc>=sc[0]),3),sep=',')
