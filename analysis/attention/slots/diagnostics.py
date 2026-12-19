"""Descriptive diagnostics only, selected after the main results. See DIAGNOSTICS.md."""
from collections import Counter, defaultdict
from itertools import product
from test_slots import HERE, read_paras, roles, flip, write


def matched_lines(ed):
    groups, _, folios = read_paras(ed)
    _, pairs = roles(groups, ed)
    ids = {(r['page'], r['paragraph']): (r['early'], r['late']) for r in pairs}
    data = {}
    for key, lines in groups.items():
        if key[1:] not in ids:
            continue
        a, b = ids[key[1:]]
        pair = [r for r in lines if r['id'] in (a, b)]
        assert len(pair) == 2 and len(pair[0]['words']) == len(pair[1]['words'])
        data[(a, b)] = (key[0], a == lines[0]['id'], b == lines[-1]['id'], pair)
    return data, folios


def effects(ed, pairs, folios, mode, same_length):
    out = defaultdict(Counter)
    refs = defaultdict(lambda: [[], []])
    lengths = [[], []]
    trim = 2 if mode == 'trim2' else 1
    for f, _, _, lines in pairs:
        left, right = [row['words'][trim:-trim] for row in lines]
        for j, words in enumerate((left, right)):
            lengths[j].extend(map(len, words))
        if same_length:
            for a, b in product(sorted(set(left)), sorted(set(right))):
                if a != b and len(a) == len(b):
                    out[a][f] += 1
                    out[b][f] -= 1
        else:
            for word in sorted(set(left) ^ set(right)):
                j = int(word in right)
                out[word][f] += 1 - 2*j
                refs[word][j].append(lines[j]['id']+'/'+str(lines[j]['words'][trim:-trim].index(word)+trim+1))
    score, count, shared = flip(out, len(folios))
    result = dict(ed=ed, mode=mode, same_length=int(same_length), pairs=len(pairs),
                  n_early=len(lengths[0]), n_late=len(lengths[1]),
                  avg_len_early=round(sum(lengths[0])/len(lengths[0]), 3),
                  avg_len_late=round(sum(lengths[1])/len(lengths[1]), 3),
                  score=int(score[0]), comparisons=count, shared_types=shared)
    words = []
    if mode == 'all' and not same_length:
        for word, c in out.items():
            plus, minus = [sum(x*sign > 0 for x in c.values()) for sign in [1, -1]]
            if plus+minus >= 2:
                words.append(dict(ed=ed, word=word, early_folios=plus, late_folios=minus,
                                  net=plus-minus, early=' '.join(refs[word][0]), late=' '.join(refs[word][1])))
    return result, sorted(words, key=lambda x: (-abs(x['net']), x['word']))


if __name__ == '__main__':
    data = {ed: matched_lines(ed) for ed in ('ZL', 'IT')}
    both = data['ZL'][0].keys() & data['IT'][0].keys()
    table, words = [], []
    for ed, (rows, folios) in data.items():
        subsets = {'all': list(rows.values()),
                   'same_lines': [p for k, p in rows.items() if k in both],
                   'first': [p for p in rows.values() if p[1]],
                   'no_first': [p for p in rows.values() if not p[1]],
                   'interior': [p for p in rows.values() if not p[1] and not p[2]],
                   'trim2': list(rows.values())}
        for mode, pairs in subsets.items():
            for same in (False, True):
                result, examples = effects(ed, pairs, folios, mode, same)
                table.append(result)
                words.extend(examples)
    write(HERE/'sensitivity.tsv', table)
    write(HERE/'words.tsv', words)
