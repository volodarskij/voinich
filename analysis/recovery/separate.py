"""Restrict a separate structural evaluation to untouched control pages."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parent
with (ROOT/'private/truth.tsv').open() as f:
    ids={r['id'] for r in csv.DictReader(f,delimiter='\t') if r['method']=='none'}
rows=[line for line in (ROOT/'public/test.jsonl').read_text().splitlines() if json.loads(line)['id'] in ids]
assert len(rows)==len(ids)==40
(ROOT/'out/empty.jsonl').write_text('\n'.join(rows)+'\n')
