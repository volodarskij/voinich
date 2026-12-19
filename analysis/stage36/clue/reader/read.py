#!/usr/bin/env python3
"""Чтение без раскрытия. Запуск из каталога reader: python3 read.py"""
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import csv
import hashlib
import math
import numpy as np

HERE = Path(__file__).resolve().parent
ITEMS = "ABCD"
PERMS = np.array(list(permutations(range(4))), dtype=np.int16)
SEED = 360231
DRAWS = 4095


def read_books():
    books = defaultdict(lambda: defaultdict(dict))
    with (HERE.parent / 'hide' / 'input.tsv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            book, group, item = (row[k] for k in ('book','group','item'))
            assert item in ITEMS and item not in books[book][group]
            books[book][group][item] = (row['head'], row['body'].split())
    return books


def rng_for(book, scope):
    key = f'{SEED} {scope} {book}'.encode()
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], 'little'))


def write_tsv(name, rows):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def objectives(M):
    """Матрицы [..., 4, 4] -> суммы по всем биекциям [..., 24]."""
    return sum(M[..., i, PERMS[:, i]] for i in range(4))


def collapse(heads, bodies):
    """Ищем пары взаимозаменяемых знаков по соседям в длинных алфавитах."""
    words = [w for b in bodies for w in b] + list(heads)
    chars = sorted(set(''.join(words)))
    if len(chars) < 40 or len({h[0] for h in heads}) != 2:
        return heads, bodies, ''
    index = {x:i for i,x in enumerate(chars)}
    n = len(index)
    context = np.zeros((n, 2, n+1))
    for w in words:
        line = [n] + [index[x] for x in w] + [n]
        for j in range(1,len(line)-1):
            context[line[j],0,line[j-1]] += 1
            context[line[j],1,line[j+1]] += 1
    V = np.sqrt(context.reshape(n,-1))
    # При одинаковом распределении соседей различия в корнях частот невелики.
    dist = np.square(V[:,None,:]-V[None,:,:]).sum(axis=-1)
    np.fill_diagonal(dist, np.inf)
    a,b = sorted({index[h[0]] for h in heads})
    dist[a,b] = dist[b,a] = -1
    conv = {}
    pairs = []
    remaining = list(range(n))
    while len(remaining)>=2:
        sub = dist[remaining][:,remaining]
        r,c = np.unravel_index(sub.argmin(), sub.shape)
        a,b = remaining[r],remaining[c]
        conv[chars[b]]=chars[a]
        pairs.append(chars[a]+chars[b])
        remaining.remove(a)
        remaining.remove(b)
    tr=str.maketrans(conv)
    return [h.translate(tr) for h in heads], [[w.translate(tr) for w in body] for body in bodies], ' '.join(pairs)


def fragments(padded, fuzzy, title=False):
    """Фрагменты с границами слова. В режиме опечаток маскируем один знак."""
    min_length = 4 if fuzzy else 2
    for start in range(len(padded)-min_length+1):
        for end in range(start+min_length, min(len(padded),start+12)+1):
            feat = padded[start:end]
            if not fuzzy:
                yield start,end,feat
                continue
            for hole in range(1,len(feat)-1):
                if title and start+hole in (1,len(padded)-2):
                    continue
                yield start,end,feat[:hole]+'?'+feat[hole+1:]


def scores(heads, bodies, fuzzy=False):
    """Матрицы заголовок × абзац, включая чужие группы как фон."""
    n = len(heads)
    index = defaultdict(dict)
    for j,body in enumerate(bodies):
        for pos,w in enumerate(body):
            for _,_,feat in fragments('^'+w+'$', fuzzy):
                row = index[feat]
                if j not in row:
                    row[j]=[pos,0]
                row[j][1]+=1
    raw = np.zeros((2, n, n))
    for i,head in enumerate(heads):
        padded = '^'+head[1:]+'$'
        # Каждой букве назначаем вес сильнейшего накрывающего её совпадения.
        all_scores = np.zeros((2, len(padded), n))
        for start,end,feat in fragments(padded, fuzzy, title=True):
            row = index.get(feat)
            if not row:
                continue
            length = len(feat)-0.58*(feat[0]=='^')-0.44*(feat[-1]=='$')
            value = (length-1-int(fuzzy))**.8*math.log((n+1)/(len(row)+.5))**.75
            for j,(pos,freq) in row.items():
                s = value*(1+0.20*math.log(freq))
                all_scores[0,start:end,j]=np.maximum(all_scores[0,start:end,j],s)
                s *= .36+math.exp(-max(0,pos-5)/8)
                all_scores[1,start:end,j]=np.maximum(all_scores[1,start:end,j],s)
        raw[:,i,:] = all_scores.sum(axis=1)/len(padded)**1.55
    return raw


def blocks(table):
    G = len(table)//4
    return table.reshape(G,4,G,4).transpose(0,2,1,3)


def assemble(heads, bodies):
    heads,bodies,pairs = collapse(heads,bodies)
    raw = scores(heads,bodies)
    lit = np.array([[h[1:] in b for b in bodies] for h in heads], dtype=float)
    vocab = set(w for body in bodies for w in body)
    holes = {w[:i]+'?'+w[i+1:] for w in vocab for i in range(1,len(w)-1)}
    near = sum(any(h[1:i]+'?'+h[i+1:] in holes for i in range(2,len(h)-1)) for h in heads if h[1:] not in vocab)
    typo = near>=8 and lit.any(axis=1).sum()<=2
    if typo:
        raw = .20*raw+.8*scores(heads,bodies,fuzzy=True)
    # Смешиваем два охвата без подбора по результату теста.
    mixture = .25*raw[0]+.75*raw[1]
    model='plain'
    if pairs:
        model='paired'
    if typo:
        model='edit'
    if lit.any(axis=1).all():
        model='copy'
        mixture=lit*10+.08*raw[0]
    return mixture, raw, lit, model, pairs


def ln_support(M):
    """Логарифм среднего экспоненциального веса по 24 биекциям."""
    Z = objectives(M)
    maximum = Z.max(axis=-1)
    return maximum + np.log(np.exp(Z-maximum[...,None]).mean(axis=-1))


def variants(mixed, broad, early):
    """Четыре измерения одного эффекта. Усечение ограничивает вклад выброса."""
    bounded = np.minimum(mixed, 2.1)
    return np.stack((objectives(broad).max(axis=-1),
                     objectives(early).max(axis=-1),
                     objectives(bounded).max(axis=-1),
                     ln_support(3*bounded)),axis=-1)


def measure(book, mixture, raw):
    # Наблюдаемые и фоновые оценки. Среднее всех чужих групп эквивалентно
    # матожиданию случайного обмена группами без фиксированных точек.
    G = len(mixture)//4
    tables = [blocks(M) for M in [mixture, *raw]]
    within = [A[np.arange(G),np.arange(G)] for A in tables]
    s = variants(*tables)
    observed = s[np.arange(G),np.arange(G)].mean(axis=0)
    cross = s[~np.eye(G,dtype=bool)].mean(axis=0)
    # Одинаковые перестановки для всех вариантов. Одну строку можно
    # фиксировать, потому что общее переименование столбцов не меняет счёт.
    rng = rng_for(book, 'null')
    samples = [observed[None,:]]
    for i in range(0,DRAWS,128):
        p = rng.integers(len(PERMS), size=(min(DRAWS-i,128),G,4))
        p[:,:,0] = 0
        idx = PERMS[p]
        mats = [np.take_along_axis(M[None],idx,axis=-1) for M in within]
        samples.append(variants(*mats).mean(axis=1))
    values=np.concatenate(samples)
    # Для каждой перестановки вычисляем наименьшее p среди вариантов.
    # Эмпирическая доля столь же малых минимумов учитывает весь выбор.
    ranks=np.stack([len(col)-np.searchsorted(np.sort(col),col-1e-10)
                    for col in values.T],axis=-1)
    winner=int(ranks[0].argmin())
    p_adj = np.mean(ranks.min(axis=-1)<=ranks[0,winner])
    valid = int(p_adj<=.01 and observed[winner]>cross[winner])
    null=values[1:].mean(axis=0)
    def clean(x):
        return round(float(x),6)
    return dict(valid=valid,p_adj=p_adj,
                test=['all','early','bounded','soft'][winner],
                score=clean(observed[winner]),null=clean(null[winner]),
                other=clean(cross[winner]),all_ratio=clean(observed[0]/cross[0]),
                early_ratio=clean(observed[1]/cross[1]),
                p_all=ranks[0,0]/len(values),p_early=ranks[0,1]/len(values),
                p_bounded=ranks[0,2]/len(values),p_soft=ranks[0,3]/len(values))


def solve(book, groups):
    order = sorted(groups)
    assert all(set(g)==set(ITEMS) for g in groups.values())
    heads,bodies = zip(*(groups[grp][item] for grp in order for item in ITEMS))
    mixture,raw,lit,method,pairs=assemble(heads,bodies)
    metrics=measure(book,mixture,raw)
    # Для предсказания фиксируем одну модель, вне зависимости от p.
    score = mixture if method=='copy' else np.minimum(mixture,2.1)+.14*mixture
    R=rng_for(book,'ties')
    guesses=[]
    details=[]
    for i,grp in enumerate(order):
        M=blocks(score)[i,i]
        costs=objectives(M)
        best=np.flatnonzero(costs>=costs.max()-1e-10)
        chosen=PERMS[R.choice(best)]
        gap=costs.max()-np.sort(costs)[-2]
        details.append(dict(book=book,group=grp,
                            targets=''.join(ITEMS[j] for j in chosen),
                            tied=len(best),gap=round(float(gap),7),
                            exact=int(blocks(lit)[i,i][np.arange(4),chosen].sum())))
        for item,idx in zip(ITEMS,chosen):
            guesses.append(dict(book=book,group=grp,item=item,
                                target=ITEMS[idx],valid=metrics['valid']))
    stats = dict(book=book,model=method, **metrics,
                 unique_heads=len(set(heads)),unique_starts=len({b[0] for b in bodies}),
                 exact=sum(d['exact'] for d in details),
                 ties=sum(d['tied']>1 for d in details),
                 mean_gap=round(np.mean([d['gap'] for d in details]),6),
                 folded_pairs=pairs)
    return guesses, stats, details


def main():
    guesses=[]
    stats=[]
    details=[]
    for book,groups in sorted(read_books().items()):
        result, record, local=solve(book,groups)
        guesses.extend(result)
        stats.append(record)
        details.extend(local)
    write_tsv('guesses.tsv',guesses)
    write_tsv('metrics.tsv',stats)
    write_tsv('groups.tsv',details)
    print('Книг',len(stats),'из них valid=1',sum(d['valid'] for d in stats),
          'групп',len(details),'строк',len(guesses))


if __name__ == '__main__':
    main()
