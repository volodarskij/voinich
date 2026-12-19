"""Recompute both blind runs and controls without writing to the archived experiment."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from package import HERE, BASE, TITLE, files

def validate_hashes():
    for folder in ('.','reader','private','probes','judge','hold'):
        for record in (HERE/folder).glob('*.sha256'):
            at=HERE if folder=='hold' else record.parent
            for line in record.read_text().splitlines():
                expected,name=line.split('  ',1)
                assert hashlib.sha256((at/name).read_bytes()).hexdigest()==expected,name
    assert (HERE/'public/pads.tsv').read_bytes()==(HERE/'private/pads.tsv').read_bytes()
    print('Previous commitments verified',flush=True)

def read(path):
    with path.open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    result={r['id']:r for r in rows}
    assert len(result)==len(rows)
    return result

def validate_answers():
    seen=set()
    for fresh,truth_file,pagefile,guesses,prefix,count in [
        (False,'private/truth.tsv','challenge','judge/predictions.tsv','reader',64),
        (True,'private/fresh.tsv','fresh','hold/discovered.tsv','hold',16)]:
        truth=read(HERE/truth_file)
        pages=[json.loads(line) for line in (HERE/f'public/{pagefile}.jsonl').read_text().splitlines()]
        ids={r['id'] for r in pages}
        assert len(pages)==len(ids)==5*count and not ids&seen
        seen.update(ids)
        assert ids=={k for k,r in truth.items() if r['method']!='negative'}
        assert Counter(truth[k]['method'] for k in ids)==dict.fromkeys(
            ['none','interval','interval_pad','parity','parity_pad'],count)
        assert len({truth[k]['message'] for k in ids if truth[k]['message']})==64
        blind=read(HERE/guesses)
        clear=read(HERE/prefix/'clear.tsv')
        unlocked=read(HERE/prefix/'unlocked.tsv')
        assert ids==blind.keys()==clear.keys()==unlocked.keys()
        for k in ids:
            m=truth[k]['method']
            txt=truth[k]['message']
            visible='' if m.endswith('_pad') else txt
            assert clear[k]['message']==blind[k]['message']==visible
            assert unlocked[k]['message']==txt
            assert unlocked[k]['method']+('_pad' if unlocked[k]['mask']=='1' else '')==m
            assert int(blind[k]['score'])==(2 if visible else int(m=='parity_pad'))
        if not fresh:
            neg=read(HERE/'reader/negative.tsv')
            assert len(neg)==96 and neg.keys()==truth.keys()-ids
            assert all(not r['message'] for r in neg.values())
            seen.update(neg)
    assert len(seen)==496
    words=[(HERE/'private'/name).read_text().splitlines() for name in ['phrases.txt','novel.txt']]
    assert len(set(words[0]+words[1]))==128
    print('496 unique pages, 128 unique phrases, all answers and classification scores verified',flush=True)

def replay(dest,workers):
    for p in files():
        copy=dest/p.relative_to(BASE)
        copy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,copy)
    root=dest/'analysis/hidden'
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
             PYTHONDONTWRITEBYTECODE='1')
    def task(cmd,outputs=()):
        for name in outputs:
            (root/name).unlink(missing_ok=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],cwd=root,env=env,check=True)
        for name in outputs:
            assert (root/name).read_bytes()==(HERE/name).read_bytes(),name
        print('OK',cmd,flush=True)
    jobs=[
        ('resilience.py',['resilience.tsv','resilience_all.tsv']),
        ('writer/generate.py',),('writer/fresh.py',),
        ('probes/memory_check.py --check',),
        ('reader/selftest.py',),
        ('original.py',['historical.tsv','historical_blocks.tsv','fabricated.json']),
        ('stats.py',['summary.tsv','results.tsv','properties.tsv','paired.tsv']),
    ]
    for name,folder,blind,pads in [
        ('challenge','reader','judge/predictions.tsv','pads'),
        ('fresh','hold','hold/discovered.tsv','fresh_pads')]:
        pages='public/'+name+'.jsonl'
        jobs.extend([(f'judge/reader.py {pages} {folder}/test.tsv',[]),
                     (f'reader/decode.py {pages} {folder}/test_clear.tsv',[]),
                     (f'reader/decode.py {pages} {folder}/test_unlocked.tsv --pads public/{pads}.tsv',[])])
    jobs.extend([('judge/reader.py public/negative.jsonl check_negative.tsv',),
                 ('reader/decode.py public/negative.jsonl test_negative.tsv',)])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(task,*job) for job in jobs]
        for future in futures:future.result()
    for f,blind in [('reader','judge/predictions.tsv'),('hold','hold/discovered.tsv')]:
        assert (root/f/'test.tsv').read_bytes()==(HERE/blind).read_bytes()
        for key in ['clear','unlocked']:
            assert (root/f/f'test_{key}.tsv').read_bytes()==(HERE/f/f'{key}.tsv').read_bytes()
    assert (root/'test_negative.tsv').read_bytes()==(HERE/'reader/negative.tsv').read_bytes()
    negative=read(root/'check_negative.tsv')
    assert negative.keys()==read(HERE/'reader/negative.tsv').keys()
    assert all(r['score']=='0' and not r['message'] for r in negative.values())
    task('viewer.py',['../../'+TITLE+'.html'])
    task('prefix.py',['prefix.tsv'])
    print('Regeneration, both readers, controls, probes and viewer reproduced.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    if not __debug__:raise SystemExit('Run without -O')
    validate_hashes()
    validate_answers()
    if args.full:
        with TemporaryDirectory() as directory:
            replay(Path(directory),args.jobs)
