"""Rebuild IVTFF locus classes and audit label overlap. Requires only Python 3.9+."""
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[1]
ZL = ANALYSIS.parent / 'data/ZL3b-n.txt'
IT = ANALYSIS / 'stage27/IT2a-n.txt'
CORPUS, LABELS = ANALYSIS / 'corpus.json', ANALYSIS / 'labels.json'
LOCUS = re.compile(r'^<(f\w+)\.(\d+),(.)([PLRC][a-z0-9])>')
WORD = re.compile('[a-z]+')
LABEL_CODES = ['Lz', 'Ls', 'Lf', 'L0', 'Ln']


def source(path):
    out = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('<f') or '.' not in line.partition('>')[0]:
            continue
        m = LOCUS.match(line)
        assert m, line
        page, n, prefix, code = m.groups()
        key = page, int(n)
        assert key not in out, key
        out[key] = (prefix, code, line[m.end():].strip())
    return out


def tokenize(text, mode):
    # Keep unreadable items as empty positions, so two-word loci never become singletons.
    text = re.sub(r'<[^>]*>', '', text.replace('<->', '.'))
    if mode != 'strict':
        text = re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]', r'\1', text)
        text = text.replace('{', '').replace('}', '')
    if mode == 'join':
        text = text.replace(',', '')
    elif mode != 'strict':
        text = text.replace(',', '.')
    return [w if WORD.fullmatch(w) else '' for w in re.split(r'[.\s]+', text) if w]


def overlap(words, vocab):
    types = set(words)
    return dict(n=len(words), hits=sum(w in vocab for w in words),
                types=len(types), shared_types=len(types & vocab))


def describe(by):
    p = [w for k, words in by.items() if k.startswith('P') for w in words]
    groups = {k: v for k, v in by.items() if not k.startswith('P')}
    groups['L_all'] = [w for k, words in by.items() if k.startswith('L') for w in words]
    groups['L_five'] = [w for k in LABEL_CODES for w in by[k]]
    vocab = set(p)
    a, b = set(by['Lz']), set(by['Ls'])
    return dict(P_tokens=len(p), P_types=len(vocab),
                against_P={k: overlap(v, vocab) for k, v in groups.items()},
                Lz_Ls_shared=sorted(a & b), Lz_Ls_jaccard=len(a & b) / len(a | b))


def audit_old(zl):
    # Use the exact supplied old words, changing only the comparison universe.
    rows = json.loads(CORPUS.read_text(encoding='utf-8'))['lines']
    labels = json.loads(LABELS.read_text(encoding='utf-8'))
    ids = {(row['folio'], row['line']) for row in rows}
    assert len(ids) == len(rows) and ids == {key for key in zl if key[0] != 'fRos'}
    bag, by_page, by_row = defaultdict(list), defaultdict(Counter), defaultdict(list)
    for row in rows:
        page = row['folio']
        code = zl[page, row['line']][1]
        for w in row['words']:
            if '?' not in w and '*' not in w:
                bag[code].append(w)
                by_page[code][page, w] += 1
                by_row[page, row['line']].append(w)
    left = {k: Counter((i['folio'], i['w']) for i in items if '?' not in i['w'])
            for k, items in labels.items()}
    # Rebuild the legacy extraction line by line and check both source and destination.
    built = defaultdict(Counter)
    for (page, n), (prefix, k, text) in zl.items():
        if page == 'fRos' or prefix not in '@&+*=' or k[0] == 'P':
            continue
        s = re.sub(r'<[^>]*>', '', text)
        s = re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]', r'\1', s)
        s = re.sub(r'\{[^}]*\}', '', s)
        s = re.sub(r'@\d+;', '?', s)
        words = [w for w in re.split(r'[.,\s]+', s) if w and '?' not in w]
        assert words == by_row[page, n], (page, n)
        built[k].update((page, w) for w in words)
    assert left == built
    assert all(not (v - by_page[k]) for k, v in left.items())
    comp = {k: v for k, v in bag.items() if k[0] == 'P'}
    comp.update({k: [i['w'] for i in items if '?' not in i['w']] for k, items in labels.items()})
    old = [w for words in bag.values() for w in words]
    return dict(rows=len(rows), tokens=len(old), types=len(set(old)),
                classes={c: sum(len(v) for k, v in bag.items() if k.startswith(c)) for c in 'PLCR'},
                contained_by_page_and_class=True, legacy_line_tokens_identical=True,
                old_labels={k: overlap(comp[k], set(old)) for k in labels},
                class_excess={k: sum((by_page[k] - v).values()) for k, v in left.items()},
                same_words_P_only=describe(comp))


def leaf(page):
    return re.split('[rv]', page)[0]


def exact_tail(strata):
    # Exact conditional distribution of total label hits under within-stratum exchangeability.
    law = [1.0]
    for labels, controls in strata:
        n, m, successes = len(labels), len(controls), sum(labels) + sum(controls)
        pmf = [math.comb(successes, j) * math.comb(n+m-successes, n-j) /
               math.comb(n+m, n) for j in range(n+1)]
        new = [0.0]*(n+len(law))
        for i, p in enumerate(law):
            for j, q in enumerate(pmf):
                new[i+j] += p*q
        law = new
    assert abs(sum(law) - 1) < 1e-10
    return sum(law[:1+sum(sum(a) for a, b in strata)])


def compare(rows, *, position='any', ends=True, distinct=False, trace=None, allowed=None):
    pages = {page for page, n, k, ws in rows if k == 'Lf'}
    excluded = {leaf(page) for page in pages}
    ref = Counter(w for page, n, k, ws in rows if k.startswith('P')
                  and leaf(page) not in excluded for w in ws if w)
    by = defaultdict(lambda: [[], []])
    for page, n, k, ws in rows:
        if page not in pages:
            continue
        label = k == 'Lf' and len(ws) == 1
        if not label and not k.startswith('P'):
            continue
        for j, w in enumerate(ws):
            if not w or (not label and position == 'edge' and j not in (0, len(ws)-1)):
                continue
            key = (page, len(w), w[0] if ends else '', w[-1] if ends else '')
            if allowed is not None and key not in allowed:
                continue
            group = by[key][0 if label else 1]
            if not distinct or w not in group:
                group.append(w)
    same = [(key, a, b) for key, (a, b) in by.items() if a and b]
    expected = lambda a, b: len(a)*sum(w in ref for w in b)/len(b)
    hit = lambda a: sum(w in ref for w in a)
    d = defaultdict(float)
    for (page, length, head, tail), a, b in same:
        d[leaf(page)] += hit(a)-expected(a, b)
        if trace is not None:
            trace.append((page, length, head, tail, ' '.join(a), ' '.join(b),
                          hit(a), hit(b), len(b), round(expected(a, b), 6)))
    n = sum(len(a) for key, a, b in same)
    actual = sum(hit(a) for key, a, b in same)
    control = sum(expected(a, b) for key, a, b in same)
    strata = [([w in ref for w in a], [w in ref for w in b]) for key, a, b in same]
    return dict(eligible=sum(len(a) for a, b in by.values()), matched=n, observed=actual,
                controls=sum(len(b) for key, a, b in same), reference_types=len(ref),
                matched_pages=len({key[0] for key, a, b in same}), standardized_control=control,
                difference_pp=100*(actual-control)/n, observed_minus_control_by_leaf=dict(d),
                exploratory_lower_tail=exact_tail(strata) if not distinct else None)


def recalc(records, mode, trace):
    rows = [(page, n, k, tokenize(text, mode))
            for (page, n), (prefix, k, text) in records.items()]
    by = defaultdict(list)
    for page, n, k, words in rows:
        by[k].extend(w for w in words if w)
    result = describe(by)
    result['n_loci'] = len(records)
    result['match'] = compare(rows, trace=trace)
    if mode == 'split':
        result['length_only'] = compare(rows, ends=False)
        edge = []
        result['edge'] = compare(rows, position='edge', trace=edge)
        result['edge_same_labels_any'] = compare(rows, allowed={t[:4] for t in edge})
        result['edge_length_only'] = compare(rows, position='edge', ends=False)
        result['distinct'] = compare(rows, distinct=True)
    return result


def main():
    zl, it = source(ZL), source(IT)
    files = (ZL, IT, CORPUS, LABELS, ANALYSIS/'extract_labels.py', ANALYSIS/'labels_analysis.py')
    out = dict(sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
               legacy=audit_old(zl))
    with (HERE/'matched.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow('source page length start end Lf P Lf_hits P_hits P_n standardized_control'.split())
        for code, records, modes in [('ZL', zl, ['split', 'join', 'strict']), ('IT', it, ['split'])]:
            for mode in modes:
                trace = [] if mode == 'split' else None
                out[code+'_'+mode] = recalc(records, mode, trace)
                if trace:
                    writer.writerows((code, *row) for row in trace)
    (HERE/'results.json').write_text(json.dumps(out, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print('Audit checks passed. Wrote results.json and matched.tsv.')


if __name__ == '__main__':
    main()
