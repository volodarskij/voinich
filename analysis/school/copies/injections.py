"""Искусственные вставки и независимая от участвующих листов модель словаря."""
from collections import defaultdict, Counter
from math import log
import random

from copies import read, exact, chains, SEED, leaf_counts, save


def main():
    rows = list(read("ZL"))
    by_hand, by_leaf, by_both = (defaultdict(Counter) for _ in range(3))
    windows = defaultdict(lambda: defaultdict(list))
    for leaf, hand, lang, _, words in rows:
        clean = [w for w in words if w]
        by_hand[hand].update(clean)
        by_leaf[leaf].update(clean)
        by_both[hand,leaf].update(clean)
        for window in exact(words, 7):
            windows[hand,lang][leaf].append(window)
    df = leaf_counts(rows)
    totals = {h:counts.total() for h,counts in by_hand.items()}
    at_leaf = Counter({x:counts.total() for x,counts in by_both.items()})
    rng = random.Random(SEED+1)

    def simulate(src, dst, mode, n):
        found = rare = 0
        correct = 0
        for _ in range(n):
            a = rng.choice(list(windows[src]))
            b = rng.choice([l for l in windows[dst] if l != a])
            original = rng.choice(windows[src][a])
            if mode == 'one':
                changes = {rng.randrange(7)}
            else:
                changes = {i for i in range(7) if rng.random() < 0.25}
            inserted = list(original)
            for i in changes:
                # Случайное другое слово из исходного текста принимающего листа.
                pool = by_leaf[b]
                while inserted[i] == original[i]:
                    inserted[i] = rng.choices(list(pool), weights=list(pool.values()))[0]
            common = set(chains(original)) & set(chains(inserted))
            if not common:
                continue
            found += 1
            rare += any(df[w] + int(w not in by_leaf[b]) <= 10 for chain in common for w in chain)

            def score(h):
                total = totals[h] - at_leaf[h,a] - at_leaf[h,b]
                def likelihood(w):
                    c = by_hand[h][w] - by_both[h,a][w] - by_both[h,b][w]
                    return log((c+0.5)/(total+0.5*len(df)))
                return sum(likelihood(w) for w in shared)

            # Симметрично по отношению к сторонам, без знания исходного окна.
            shared = min(common)
            delta = score(src[0]) - score(dst[0])
            correct += (delta > 0) + 0.5*(delta == 0)
        return (''.join(src), ''.join(dst), mode, n, found, rare, correct)

    output = []
    for mode in ('one','p25'):
        for u,v in [(('1','A'),('2','B')), (('2','B'),('3','B'))]:
            p, q = (simulate(s,t,mode,2000) for s,t in [(u,v),(v,u)])
            output += [p,q]
            print(mode, u,v, 'найдено',p[4]+q[4], 'с редким',p[5]+q[5],
                  'из 4000, точность направления при обнаружении',
                  round((p[6]/p[4]+q[6]/q[4])/2,4))
    save('injected.tsv', ['source','target','mode','trials','detected','rare','correct_direction'], output)


if __name__ == '__main__':
    main()
