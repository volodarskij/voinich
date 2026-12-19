"""Reproduce the early German article sample. Python 3.10+, standard library only."""
import argparse
import hashlib
import itertools
import json
import re
import statistics
import unicodedata
import urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
BASE = ("https://www.linguistik.hu-berlin.de/de/institut/professuren/"
        "korpuslinguistik/forschung/ridges-projekt/download-files/v9/")
SOURCES = {
    "megenberg1482": ["buchdernatur-canamellis-1482-vonmegenberg"],
    "gart1487": ["gartdergesundheit-1487-voncuba", "gartdergesundheit-c15-23-1487-cuba",
                 "gartdergesundheit-c23-33-1487-cuba"],
    "bock1539": ["newkreuetterbuch-1539-bock", "newkreuetterbuch-cxxxiiij-cxxxviij-1539-bock"],
    "fuchs1543": ["newkreuterbuch-1543-fuchs", "newkreuterbuch-c19-25-1543-fuchs"],
}


def fetch(force):
    hashes = {line.split()[1]: line.split()[0]
              for line in (ROOT / 'sha256.txt').read_text().splitlines()}
    (ROOT / 'raw').mkdir(exist_ok=True)
    for name in itertools.chain.from_iterable(SOURCES.values()):
        path = ROOT / 'raw' / (name + '.xlsx')
        if force or not path.is_file():
            with urllib.request.urlopen(BASE + path.name, timeout=60) as response:
                data = response.read()
        else:
            data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[path.name]:
            raise ValueError(f'Source changed: {path.name}. Check the RIDGES workbook.')
        if force or not path.is_file():
            path.write_bytes(data)


def read(name):
    """Read annotated, merged spans, without replicating the token in every cell."""
    with ZipFile(ROOT / 'raw' / (name + '.xlsx')) as book:
        strings = [''.join(t.itertext()) for t in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        tree = ET.fromstring(book.read('xl/worksheets/sheet1.xml'))
    columns, rows, end = {}, {}, {}
    for row in tree.find('{*}sheetData'):
        idx = int(row.get('r'))
        for cell in row:
            col = re.match('[A-Z]+', cell.get('r'))[0]
            val = cell.findtext('{*}v')
            if not val:
                continue
            if cell.get('t') == 's':
                val = strings[int(val)].strip()
            if idx == 1:
                columns[col] = val
            elif columns.get(col) in {'clean', 'norm', 'lb', 'head', 'note'}:
                rows.setdefault(idx, {})[columns[col]] = val
    for cell in tree.findall('.//{*}mergeCell'):
        col, first, last = re.fullmatch(r'([A-Z]+)(\d+):[A-Z]+(\d+)', cell.get('ref')).groups()
        if columns.get(col) in {'norm', 'note', 'head'}:
            end[columns[col], int(first)] = int(last)
    return rows, end


def distance(s, t):
    """The norm layer disambiguates only the alternatives explicitly listed in clean."""
    prev = list(range(len(t)+1))
    for i, a in enumerate(s, start=1):
        curr = [i]
        for j, b in enumerate(t, start=1):
            curr.append(min(prev[j]+1, curr[j-1]+1, prev[j-1]+int(a != b)))
        prev = curr
    return prev[-1]


def tokens(rows, end):
    selected = {}
    norm_start = norm_end = -1
    norm = ''
    for idx, row in rows.items():
        if idx > norm_end:
            norm_start, norm_end = idx, end.get(('norm', idx), idx)
            norm = row.get('norm', '').lower()
        token = row.get('clean', '')
        if not token:
            continue
        if token == 'unknown':
            token = '[…]'
        if '|' in token:
            options = token.split('|')
            token = min(options, key=lambda x: distance(x.lower(), norm)) if norm else options[0]
        # Only undo line breaks within a norm token. Keep other historical spaces.
        if norm_start < idx <= norm_end and 'lb' in row and selected:
            prev = next(reversed(selected))
            if prev >= norm_start:
                selected[prev] += token
                continue
        selected[idx] = token
    return selected


def section(name, book):
    rows, end = read(name)
    words = tokens(rows, end)

    def chunk(a, b, omit=()):
        return ' '.join(words[i] for i in range(a, b) if i in words and i not in omit)

    # In Megenberg, RIDGES head spans sometimes start two rows early.
    # Check paragraph markers against the actual transcribed words throughout.
    if book == 'megenberg1482':
        heads = {}
        for i, token in words.items():
            if token == '¶' and words.get(i+1, '').lower() == 'von':
                assert words[i+2] in {'dem', 'der', 'den'}
                stop = {702:707, 1273:1278, 4484:4490}.get(i, i+4)
                if words.get(stop) == '-':
                    stop += 1
                heads[i] = (stop, chunk(i, stop))
        assert len(heads) == 25
        omit = set()
    else:
        heads, omit = {}, set()
        heading_end = -1
        for i, row in rows.items():
            for kind in ('head', 'note'):
                if kind not in row:
                    continue
                stop = end.get((kind, i), i) + 1
                omit.update(range(i, stop))
                if kind == 'head':
                    heading = chunk(i, stop)
                    if i < heading_end:
                        continue
                    if book == 'gart1487':
                        # Separate title and chapter number spans in the first workbook.
                        if not re.search(r'Capit(?:el|ulum)', heading):
                            assert 'head' in rows[stop]
                            stop = end['head', stop] + 1
                    elif not re.match(r'^Von (?!de[nrm] )', heading):
                        continue
                    elif book == 'bock1539' and heading.endswith('Gertwurtz /'):
                        stop = end['head', stop] + 1
                    heading_end = stop
                    heads[i] = (stop, chunk(i, stop))

    def body(a, b):
        return chunk(a, b, omit).strip()
    parts = []
    left = min(heads)
    if left > 2 and book == 'gart1487':
        parts.append((None, None, body(2, left), [name, 2, left-1]))
    stops = [*heads][1:] + [max(rows) + 1]
    for (a, (start, heading)), b in zip(heads.items(), stops):
        if book == 'megenberg1482':
            plant = re.sub(r'^¶ [Vv]on de[mrn] ', '', heading).rstrip('- ')
        elif book == 'gart1487':
            plant = re.split(r' Das | Capitulum| Capitel| [xvi]+ Capitel', heading)[0].rstrip(' .:')
        elif book == 'bock1539':
            plant = heading.split(' / ca.')[0].split(' / Das')[0].removeprefix('Von ')
        else:
            plant = heading.split(' .')[0].removeprefix('Von ')
        names = re.split(' / | oder ', plant)
        assert names and all(re.fullmatch(r'[^\W\d_]+(?: [^\W\d_]+)*', s) for s in names), heading
        parts.append((heading, names, body(start, b), [name, a, b-1]))
    return parts


def extract():
    articles, trace = [], []
    for book, names in SOURCES.items():
        for name in names:
            parts = section(name, book)
            # Drop the last entry in each extract unless the next file continues it.
            if name != 'gartdergesundheit-c15-23-1487-cuba':
                parts.pop()
            for heading, labels, text, span in parts:
                if heading is None:
                    assert trace[-1]['heading'].startswith('Rosenmaryn ')
                    articles[-1]['text'] = articles[-1]['text'].rstrip(' ¶') + ' ' + text
                    trace[-1]['spans'].append(span)
                    continue
                key = f'{book}-{names.index(name)+1}-{span[1]:04d}'
                entry = dict(id=key, label=labels[0], text=text)
                if labels[1:]:
                    entry['aliases'] = labels[1:]
                articles.append(entry)
                trace.append(dict(id=key, heading=heading, spans=[span]))
    assert len(articles) == len({x['id'] for x in articles}) == 71
    assert len({x['text'] for x in articles}) == len(articles)
    assert all(len(x['text'].split()) > 25 and '|' not in x['text'] for x in articles)
    return articles, trace


def words(s):
    return re.findall(r'[^\W\d_]+', unicodedata.normalize('NFC', s).lower())


def positions(text, label):
    n = len(label)
    return [i+1 for i in range(len(text)-n+1) if text[i:i+n] == label]


def summarize(entries):
    data = [(words(x['text']), words(x['label'])) for x in entries]
    hits = [positions(t, label) for t, label in data]
    other = [bool(positions(t, label)) for i, (_, label) in enumerate(data)
             for j, (t, _) in enumerate(data) if i != j]
    return dict(n=len(data), exact=sum(map(bool, hits)), two_or_more=sum(len(h)>=2 for h in hits),
                first_10=sum(bool(positions(t[:10], lab)) for t, lab in data),
                after_10=sum(bool(positions(t[10:], lab)) for t, lab in data),
                words=sum(len(t) for t,_ in data), median_words=statistics.median(len(t) for t,_ in data),
                other_hits=sum(other), other_pairs=len(other))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true', help='Fetch even cached sources and check hashes')
    fetch(parser.parse_args().download)
    articles, trace = extract()
    stats = {'all': summarize(articles)}
    for book in SOURCES:
        stats[book] = summarize([a for a in articles if a['id'].startswith(book)])
    stats['herbals'] = summarize([a for a in articles if not a['id'].startswith('megenberg')])
    for name, obj in [('articles', articles), ('source_rows', trace), ('summary', stats)]:
        (ROOT / (name+'.json')).write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
