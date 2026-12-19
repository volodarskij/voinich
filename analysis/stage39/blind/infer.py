"""Слепое чтение. Вход — только pages.json, все пути относительно скрипта."""
from pathlib import Path
from collections import Counter, defaultdict
from math import exp, log, lgamma, sqrt
from functools import lru_cache
import csv
import json

root = Path(__file__).resolve().parent
books = json.loads((root / 'pages.json').read_text())

@lru_cache(None)
def logcomb(n, k):
    return lgamma(n+1)-lgamma(k+1)-lgamma(n-k+1)

def logtail(n, a, b, hits):
    """log P(X>=hits) при случайном совпадении множеств размера a, b."""
    vals = [logcomb(a, i) + logcomb(n-a, b-i) - logcomb(n,b)
            for i in range(hits, min(a,b)+1)]
    peak = max(vals)
    return min(0, peak + log(sum(exp(v-peak) for v in vals)))

def scan(pages):
    vocab = Counter()
    zfreq = Counter()
    by_neighbor = defaultdict(list)
    columns = Counter()
    eligible = Counter()
    possible = 0
    lengths = set()
    for p, page in enumerate(pages):
        for i, line in enumerate(page):
            words = line.split()
            lengths.add(len(words))
            vocab.update(w for w in words if w.startswith('x'))
            zfreq.update(w for w in words if w.startswith('z'))
            possible += max(len(words)-1, 0)
            for s in (-1, 1):
                for j, w in enumerate(words):
                    if not 0 <= j+s < len(words):
                        continue
                    u = words[j+s]
                    columns[s, u] += 1
                    if w.startswith('z'):
                        eligible[s] += 1
                        if u.startswith('x'):
                            by_neighbor[s,u].append((p,i,j,words))
    candidates = []
    m = 2*len(vocab)
    for (s,u), occ in by_neighbor.items():
        h = len(occ)
        q = Counter(row[j] for _,_,j,row in occ)
        div = exp(-sum(c/h * log(c/h) for c in q.values()))
        p = logtail(possible, eligible[s], columns[s,u], h)
        assoc = max(0., -p-log(m))/log(10)
        selectivity = h / vocab[u]
        candidates.append(dict(side=s, unit=u, pairs=h, count=vocab[u],
             pages=len(set(a for a,_,_,_ in occ)),
             hist=[q['z'+str(i)] for i in range(1,5)],
             selectivity=selectivity, evidence=assoc, diversity=div,
             score=h/sqrt(vocab[u])*(0.05+(div-1)**.65), occurrences=occ))
    # В однородных книгах измеряем избыток повторов даже для единственной формы.
    regular = len(pages)==24 and all(len(p)==20 for p in pages) and lengths=={8}
    if regular:
        best = max(candidates, key=lambda a: (a['evidence'], a['pairs'] / a['count']**.45))
    else:
        # В текстах со множеством устойчивых выражений предпочитаем разнообразие форм.
        best = max((a for a in candidates if a['pairs']>=5),key=lambda a:a['score'])
    return regular, best, zfreq

def infer(pages):
    regular, best, zfreq = scan(pages)
    # Уровни уверенности эвристические. Код не получает меток классов.
    h, sel = best['pairs'], best['selectivity']
    if regular:
        if h>=5 and sel>=.35 and best['evidence']>=2:
            group, prob = ('strong', .64) if h>=18 else ('weak', .55)
        else:
            group, prob = 'background', .08
    elif sel>=.3 and best['evidence']>=2:
        group, prob = 'variable-positive', (.86 if best['diversity']>3 else .65)
    else:
        group, prob = 'variable-negative', (.25 if best['evidence']>=2 else .12)
    pred=dict(prob=prob, unit=best['unit'], side=best['side'], key=[1,2,3,4])
    return pred, group, best, zfreq

if __name__ == '__main__':
    predictions = {}
    groups = Counter()
    counts = defaultdict(Counter)
    paired = defaultdict(Counter)
    with (root/'diagnostics.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['id','group','side','unit','pairs','count','pages','z1','z2','z3','z4','selectivity','minus_log10_p_adjusted','effective_forms'])
        for k,pages in books.items():
            pred,group,b,z = infer(pages)
            h=b['hist']
            predictions[k]=pred
            groups[group]+=1
            counts[group].update(z)
            paired[group].update({'z'+str(i+1):x for i,x in enumerate(h)})
            writer.writerow([k,group,b['side'],b['unit'],b['pairs'],b['count'],b['pages'],*h,round(b['selectivity'],4),round(b['evidence'],3),round(b['diversity'],3)])
    for g,v in groups.items():
        print(g, v, paired[g],counts[g]-paired[g])
    (root/'pred.json').write_text(json.dumps(predictions,indent=2)+'\n')
