"""Count EVA strings in determinate tokens. Search also within each single locus, dropping word boundaries."""
import csv
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
sys.dont_write_bytecode = True
import iv  # same IVTFF parser as the other stage30 tests


def run():
    with (BASE / 'counts.tsv').open('w') as f, (BASE / 'readings.tsv').open('w') as s:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        examples = csv.writer(s, delimiter='\t', lineterminator='\n')
        out.writerow(['book','commas','scope','tokens','query','whole_tokens','tokens_containing',
                      'rows_containing_ignoring_spaces','whole_loci_le_10','contains_examples_le_10'])
        examples.writerow(['book','locus','kind','text'])
        for book in ('ZL', 'IT'):
            if not iv.FILES[book].exists():
                if book == 'ZL':
                    raise FileNotFoundError(iv.FILES[book])
                print('IT is unavailable')
                continue
            for join in (True, False):
                rows = iv.read(book, join=join)
                if join:
                    for line in ['f2r.12','f2r.14','f2r.15','f2v.5','f23v.12','f66r.55',
                                 'f99v.29','f99v.30']:
                        item = next((r for r in rows if r.name == line), None)
                        examples.writerow([book,line,item.kind if item else '-',item.raw if item else '-'])
                for scope in ('P', 'all_except_f2r.15'):
                    selected = [r for r in rows if r.name != 'f2r.15' and
                                (scope != 'P' or r.kind.startswith('P'))]
                    tokens = [(r.name, w) for r in selected for w in r.words if w]
                    # Unknown tokens block a match. Treat a gap at a drawing as a
                    # possible adjacency for the boundary-free sensitivity check.
                    lines = [''.join(w or '?' for w in r.words) for r in selected]
                    for pat in ['ios', 'an', 'on', 'iosanon', 'iosaron', 'ytoail',
                                'rot', 'i', 'o', 's', 'a', 'n', 'r', 't', 'p', 'g']:
                        has = [(n,w) for n,w in tokens if pat in w]
                        exact = [n for n,w in has if pat == w]
                        out.writerow([book,'join' if join else 'split',scope,len(tokens),pat,len(exact),
                                      len(has),sum(pat in l for l in lines),
                                      ' '.join(exact) if len(exact)<=10 else '',
                                      ' '.join(f'{n}/{w}' for n,w in has) if len(has)<=10 else ''])


if __name__ == '__main__':
    run()
