"""Повторный расчёт и проверка всех полей включая вызов choose для каждой строки."""
import hashlib
import os
import subprocess
import sys
import reader
from csv import DictReader


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    paths = [reader.HERE / f for f in ('guesses.tsv', 'diagnostics.tsv')]
    frozen = [digest(p) for p in paths]
    subprocess.run([sys.executable, str(reader.HERE / 'reader.py')], check=True,
                   env={**os.environ, 'PYTHONHASHSEED': '137'})
    assert frozen == [digest(p) for p in paths]
    data = reader.read(reader.INPUT)
    assert len(data) == 81 and all(len(v) == 24 for v in data.values())
    source = {(b, i): row for b, rows in data.items() for i, row in rows}
    assert len(source) == 1944
    with paths[0].open(encoding='utf-8') as f:
        rows = DictReader(f, delimiter='\t')
        assert rows.fieldnames == ['book','item','target','valid','meaning']
        for d in rows:
            b = d['book']
            query, A, B = [' '.join(w) for w in source.pop((b, d['item']))]
            assert d['target'] in ('A','B') and reader.choose(b, query, A, B) == d['target']
            for k in ('valid','meaning'):
                assert d[k] in ('0','1') and int(d[k]) == reader.trained().tests[b][k]
    assert not source
    for p in (reader.INPUT, reader.HERE/'reader.py', *paths):
        print(digest(p), p.name)
    print('Все проверки пройдены')


if __name__ == '__main__':
    main()
