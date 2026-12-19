"""Frozen ZL ensemble, applied to each generated record as a separate page."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SEQUENCE = BASE/'memory/sequence'
PUBLIC = HERE.parent/'public'
METHODS = ('none','interval','interval_pad','parity','parity_pad','negative')
TASKS = ('prefix','kt')
NREP = 10000
sys.dont_write_bytecode = True


def load():
    with (HERE.parent/'private/truth.tsv').open(encoding='utf-8') as f:
        truth = {r['id']:(r['lang'],r['method'],int(r['block']))
                 for r in csv.DictReader(f, delimiter='\t')}
    pages = []
    for src, n in [('challenge',320), ('negative',96)]:
        data = (PUBLIC/(src+'.jsonl')).read_text(encoding='utf-8').splitlines()
        assert len(data) == n
        for line in data:
            p = json.loads(line)
            lang, method, block = truth.pop(p['id'])
            assert lang == p['lang'] and lang in ('A','B') and method in METHODS
            assert (src == 'negative') == (method == 'negative')
            assert len(p['lines']) == 30 and all(len(row)==10 for row in p['lines'])
            assert all(w and set(w) <= set('oeaydiklrtnqshcpfmg') for row in p['lines'] for w in row)
            pages.append(dict(p,method=method,block=block))
    assert not truth
    for m in METHODS:
        blocks = sorted(p['block'] for p in pages if p['method']==m)
        assert blocks == list(range(64,160) if m=='negative' else range(64))
    assert all(len({p['lang'] for p in pages if p['block']==b})==1 for b in range(160))
    return pages


def infer(pages):
    # Run as a standalone script. Guard against shadowing legacy modules with namesakes.
    sys.path[:0] = [str(BASE/'reverse'), str(SEQUENCE)]
    import probe
    for name, folder in [('probe','reverse'),('corpus','reverse'), ('iv','stage30'),
                         ('prepare','ai33/scribe'), ('inputs','memory/sequence'),
                         ('train','memory/sequence'), ('models','memory/sequence')]:
        assert Path(sys.modules[name].__file__).resolve() == BASE/folder/(name+'.py')
    assert probe.D == SEQUENCE and probe.FOLDS[0]=='T' and probe.SEEDS==[34,97]
    assert probe.NAMES == ['kt','prefix'] and probe.LIMITS[:3] == ['line','paragraph','page']
    book = {p['id']:p['lines'] for p in pages}
    lines = [(SimpleNamespace(p=p['id'], lang=p['lang'], q='T', hand='-', ill='-',
                              start=i%5==0, end=i%5==4, cuts=['.']*9),i)
             for p in pages for i in range(30)]
    raw = probe.build_raw(lines,book)
    assert (raw['q']=='T').all()
    offset = 100000 * raw['task']
    page = raw['page']-offset-1
    line = raw['line']-offset-1
    assert np.array_equal(page,line//30)
    assert np.array_equal(raw['paragraph']-offset-1,line//5)
    assert not raw['style'][:,4].any()
    assert np.array_equal(raw['style'][:,2],line%5==0)
    # Legacy batches() rejects empty folds. Retain the original fold index of T.
    probe.FOLDS = probe.FOLDS[:1]
    nets = {}
    bits = probe.measure(raw,nets,'ZL')
    assert len(nets[0])==6 and np.isfinite(bits).all()
    # Predictions agree up to rounding where two resets provide the same history.
    for scope, a, b in [('paragraph',0,1),('page',1,2)]:
        _, first = np.unique(raw[scope],return_index=True)
        assert np.allclose(bits[a,first],bits[b,first],atol=1e-5,rtol=0.)
    out = []
    for t, task in enumerate(probe.NAMES):
        mask = raw['task']==t
        ix = page[mask]
        counts = np.bincount(ix,minlength=len(pages))
        assert np.all(counts>0)
        totals = np.array([np.bincount(ix,weights=cost[mask]) for cost in bits])
        for p,n,(a,b,c) in zip(pages,counts,totals.T):
            out.append(dict(id=p['id'],lang=p['lang'],method=p['method'],block=p['block'],
                            task=task,n=int(n),line_bits=float(a),
                            paragraph_bits=float(b),page_bits=float(c)))
    return out


def summarize(rows):
    out = []
    for group in (*METHODS,'encoded','challenge'):
        methods = {'encoded':METHODS[1:-1],'challenge':METHODS[:-1]}.get(group,[group])
        for lang in ('all','A','B'):
            selected = [r for r in rows if r['method'] in methods and (lang=='all' or r['lang']==lang)]
            for task in TASKS:
                subset = [r for r in selected if r['task']==task]
                # Resample whole matched blocks within language, retaining each method.
                totals = []
                samples = []
                rng = np.random.default_rng(3497)
                for label in ('A','B'):
                    part = [r for r in subset if r['lang']==label]
                    if not part:
                        continue
                    _, ix = np.unique([r['block'] for r in part],return_inverse=True)
                    x = np.array([[r[k] for k in ('n','line_bits','paragraph_bits','page_bits')]
                                  for r in part],dtype=float)
                    blocks = np.zeros((max(ix)+1,4))
                    np.add.at(blocks,ix,x)
                    n = len(blocks)
                    assert len(part)==n*len(methods)
                    totals.append(blocks.sum(axis=0))
                    samples.append(blocks[rng.integers(n,size=(NREP,n))].sum(axis=1))
                n,a,b,c = np.sum(totals,axis=0)
                den,x,y,z = np.sum(samples,axis=0).T
                lo,hi = np.quantile((x-y)/den,[.025,.975])
                l2,h2 = np.quantile((y-z)/den,[.025,.975])
                out.append(dict(group=group,lang=lang,task=task,pages=len(subset),n=int(n),
                                line=a/n,paragraph=b/n,page=c/n,
                                paragraph_gain=(a-b)/n,paragraph_lo=lo,paragraph_hi=hi,
                                page_gain=(b-c)/n,page_lo=l2,page_hi=h2))
    return out


def table(rows):
    text = io.StringIO()
    f = csv.DictWriter(text,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
    f.writeheader()
    for r in rows:
        f.writerow({k:f'{v:.12f}' if isinstance(v,float) else v for k,v in r.items()})
    return text.getvalue()


def hashes():
    deps = [BASE/folder/(module+'.py') for folder,modules in [
        ('reverse',['probe','corpus']),('memory/sequence',['inputs','models','train']),
        ('stage30',['iv']),('ai33/scribe',['prepare'])] for module in modules]
    deps += [SEQUENCE/'ZL/weights'/f'{net}_{seed}_0.pt'
             for net in ('rnn','lstm','mamba') for seed in (34,97)]
    deps += [PUBLIC/'challenge.jsonl',PUBLIC/'negative.jsonl',HERE.parent/'private/truth.tsv']
    import os
    return ''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {os.path.relpath(p,HERE)}\n' for p in deps)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true',help='Replay and check saved tables, without overwriting them')
    args = parser.parse_args()
    digest = hashes()
    if args.check:
        assert (HERE/'inputs.sha256').read_text() == digest
    pages = load()
    rows = infer(pages)
    summary = summarize(rows)
    for name, data in [('pages.tsv',rows),('summary.tsv',summary)]:
        target = HERE/name
        if args.check:
            saved = list(csv.DictReader(target.read_text().splitlines(),delimiter='\t'))
            assert len(saved)==len(data)
            for x,y in zip(saved,data):
                assert x.keys()==y.keys()
                for key,v in y.items():
                    if isinstance(v,float):
                        scale = y['n'] if key.endswith('_bits') else 1
                        assert abs(float(x[key])-v) <= 1e-6*scale, (name,key,x[key],v)
                    else:
                        assert x[key]==str(v)
        else:
            target.write_text(table(data),encoding='utf-8')
    if not args.check:
        (HERE/'inputs.sha256').write_text(digest)
    print(f"OK: {len(pages)} pages, {sum(r['n'] for r in rows)} events, {len(summary)} summary rows")


if __name__ == '__main__':
    main()
