"""Group equal windows of the Voynich IVTFF readings by SHA-256. Python 3.10+."""
import csv
from hashlib import sha256
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
SOURCE = BASE.parent / 'stage61/out/manuscript.tsv'
OUT = BASE / 'out'
MODES = ('ZL', 'IT', 'ZL+')
BASIC = re.compile('[oeaydiklrtnqshcpfmg]+')
EXTENDED = re.compile(r"(?:[A-Za-z']|@\d+;)+")


def words(raw, join=False, extended=False):
    text = re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>', '', raw).strip()
    text = re.sub(r'\[[^\]]*\]', '?', text).replace('{', '').replace('}', '')
    if join:
        text = text.replace(',', '')
    tokens = re.split(r'<->|<~>|[.,]|\s+', text.strip('., '))
    pattern = EXTENDED if extended else BASIC
    return [token if pattern.fullmatch(token) else '' for token in tokens]


def read(mode, extended=False):
    edition = mode[:2]
    lines = {}
    with SOURCE.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            if row[edition]:
                name = row['locus']
                assert name not in lines
                lines[name] = [row[edition + '_type'][1:], words(row[edition], mode.endswith('+'), extended)]
    return lines


def groups(lines, size):
    # size zero is a whole record. Retain every start, including overlaps.
    matches = {}
    for name, (kind, line) in lines.items():
        width = size or len(line)
        for start in range(len(line) - width + 1):
            part = line[start:start+width]
            if not part or '' in part:
                continue
            value = ' '.join(part)
            digest = sha256(value.encode('utf-8')).hexdigest()
            if digest not in matches:
                matches[digest] = (value, [])
            actual, places = matches[digest]
            if actual != value:
                raise ValueError(f'Unequal strings for {digest}')
            places.append((name, start+1))
    return matches


def write_tsv(filename, fields, rows):
    with (OUT / filename).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)


def paragraph(lines, name):
    return lines[name][0].startswith('P')


def stats(mode, scope, size, counts):
    repeated = [n for n in counts if n > 1]
    return [mode, scope, size or 'line', sum(counts), len(counts), len(repeated),
            sum(repeated), sum(n*(n-1)//2 for n in repeated)]


def scan():
    OUT.mkdir(exist_ok=True)
    summary, repeated, index, variants, on_disk = [], [], {}, {}, []
    targets = ('ol shedy qokedy qokeedy', 'ol shedy qokedy', 'shedy qokedy qokeedy',
               'qokedy qokeedy qokeedy', 'qokeedy qokeedy chedy', 'shedy qol shedy qokaiin')
    for mode in MODES:
        lines = read(mode)
        print(mode, len(lines), 'records', sum(len(row) for kind, row in lines.values()), 'slots')
        normalized = '\n'.join(' '.join(w or '?' for w in line) for kind, line in lines.values())
        on_disk.append((mode, len(lines), sha256(normalized.encode()).hexdigest()))
        index[mode] = dict(lines=lines, groups={})
        for size in range(0, 6):
            sets = groups(lines, size)
            counts, p_counts = [], []
            hits = []
            for digest, (s, places) in sets.items():
                length = len(places)
                p = sum(paragraph(lines, name) for name, pos in places)
                counts.append(length)
                if p:
                    p_counts.append(p)
                if length < 2:
                    continue
                hits.append([s, digest, p, places])
                repeated.append([mode, size or 'line', s, digest, length, p,
                                 ' '.join(f'{name}:{pos}' for name, pos in places)])
            summary.append(stats(mode, 'all', size, counts))
            summary.append(stats(mode, 'P', size, p_counts))
            index[mode]['groups'][size] = sorted(hits, key=lambda h: (-len(h[3]), h[0]))
            if size == 5 and hits:
                raise ValueError('Longer repeats possible. Extend the scan.')
            for phrase in targets:
                if size == len(phrase.split()):
                    key = sha256(phrase.encode()).hexdigest()
                    records = sets.get(key, (phrase, []))[1]
                    variants[mode, phrase] = [(a, b) for a, b in records if paragraph(lines, a)]

    common = []
    for phrase in targets:
        places = [variants[m, phrase] for m in MODES]
        names = sorted(set().union(*({a for a, b in loc} for loc in places)))
        for name in names:
            cells = [','.join(str(b) for a,b in loc if a == name) for loc in places]
            common.append([phrase, sha256(phrase.encode()).hexdigest(), name, *cells, int(all(cells))])

    # An extra check for rare symbols, e.g. v, x and @172; on the circular line f57v.3.
    extended = []
    for mode in MODES[:2]:
        lines = read(mode, extended=True)
        for size in range(4, max(len(line) for kind, line in lines.values())+2):
            sets = groups(lines, size)
            counts = [len(p) for s,p in sets.values()]
            p_counts = [sum(paragraph(lines, a) for a,b in p) for s,p in sets.values()]
            summary.append(stats(mode + '_extended', 'all', size, counts))
            summary.append(stats(mode + '_extended', 'P', size, [n for n in p_counts if n]))
            for key,(s, places) in sets.items():
                if len(places)>1:
                    extended.append([mode, size, s, key, ' '.join(f'{a}:{b}' for a,b in places)])
            if max(counts, default=0) < 2:
                break

    write_tsv('summary.tsv', 'mode scope length windows distinct repeated_types repeated_windows equal_pairs', summary)
    write_tsv('matches.tsv', 'mode length text sha256 occurrences paragraph_occurrences starts', repeated)
    write_tsv('selected.tsv', 'text sha256 line ZL IT ZL_joined in_all_three', common)
    write_tsv('extended.tsv', 'mode length text sha256 starts', extended)
    write_tsv('corpus.tsv', 'mode records sha256', on_disk)
    write_tsv('inputs.tsv', 'filename sha256', [(str(f.relative_to(BASE.parents[1])), sha256(f.read_bytes()).hexdigest()) for f in
              [SOURCE, BASE.parents[1]/'data/ZL3b-n.txt', BASE.parent/'stage27/IT2a-n.txt'] if f.exists()])
    return index


if __name__ == '__main__':
    scan()
