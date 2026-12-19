"""Make a standalone local reader. Uses the unmodified cached Yale photographs."""
import base64
import csv
from hashlib import sha256
import json
from zipfile import ZipFile
from scan import BASE, OUT, read, scan, write_tsv

# First word and length in ZL. Each name matches the Explorer line identifier.
VIEWS = [('f84r.22', 4, 6), ('f75v.47', 5, 4), ('f84r.15', 3, 3),
         ('f108r.48', 9, 3), ('f108v.52', 3, 3)]
ARCHIVE = BASE.parent / 'stage30/refs/explorer.zip'


def images(index):
    manifest = []
    result = {}
    with ZipFile(ARCHIVE) as ref:
        for name, start, n in VIEWS:
            page = name.split('.')[0]
            record = json.loads(ref.read('data/v1/folio/' + page + '.json'))
            by_id = {w[0]: w for w in record['words']}
            segment = [by_id[f'{name}.w{i}'] for i in range(start, start+n)]
            text = [w[3] for w in segment]
            assert text == index['ZL']['lines'][name][1][start-1:start-1+n]
            for mode in ('ZL+', 'IT'):
                row = index[mode]['lines'][name][1]
                assert any(row[i:i+n] == text for i in range(len(row)))
            photo = (BASE.parent / f'stage38/cache/{page}.jpg').read_bytes()
            boxes = [w[2] for w in segment]
            assert photo.startswith(b'\xff\xd8')
            result[name] = dict(width=record['width'], height=record['height'], boxes=boxes,
                                bifolio=record['bifolio'], ref=record['service']+'/full/full/0/default.jpg',
                                photo=base64.b64encode(photo).decode('ascii') if name != 'f84r.15' else '')
            for word in segment:
                manifest.append([word[0],word[3],*word[2],','.join(word[7]),record['bifolio'],
                                 result[name]['ref'],sha256(photo).hexdigest()])
    write_tsv('coordinates.tsv', 'id ZL x1 y1 x2 y2 tiers bifolio url photo_sha256', manifest)
    return result


def main():
    corpus = scan()
    rings = {}
    for mode in ('ZL','IT'):
        line = read(mode, extended=True)['f57v.3'][1]
        blocks = [line[i:i+17] for i in range(0,68,17)]
        rings[mode] = dict(blocks=blocks, tail=line[68:],
                          hashes=[sha256(' '.join(b).encode()).hexdigest() if all(b) else '' for b in blocks])
    with (BASE / 'control/summary.tsv').open() as f:
        control = list(csv.DictReader(f, delimiter='\t'))
    with (OUT / 'summary.tsv').open() as f:
        summary = list(csv.DictReader(f,delimiter='\t'))
    data = dict(corpus=corpus, scans=images(corpus), control=control, summary=summary, rings=rings)
    content = (BASE / 'viewer.template').read_text(encoding='utf-8')
    payload = json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('<', r'\u003c')
    assert content.count('/*DATA*/') == 1
    (BASE / 'index.html').write_text(content.replace('/*DATA*/',payload),encoding='utf-8')


if __name__ == '__main__':
    main()
