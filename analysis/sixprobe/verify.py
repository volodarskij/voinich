"""Reproduce the local analysis and verify the central diagnostic claims."""
import subprocess
import sys
import csv
from pathlib import Path
import hashlib

BASE=Path(__file__).resolve().parent
def snapshot():
    return {f.relative_to(BASE):hashlib.sha256(f.read_bytes()).hexdigest()
            for f in BASE.rglob('*') if f.suffix in ('.tsv','.txt')}
def run(name,expected=None,args=()):
    f=BASE/(name+'.py')
    print('Running',name,flush=True)
    s=subprocess.check_output([sys.executable,'-B',f.name,*args],cwd=f.parent)
    if expected:
        assert (BASE/expected).read_bytes()==s, name
def table(name):
    with (BASE/(name+'.tsv')).open() as f:
        return list(csv.DictReader(f,delimiter='\t'))
def main():
    before=snapshot()
    for path,expected in [('report','results.txt'),('transfer','transfer.txt'),('blocks','blocks.txt'),
           ('five','five.txt'),('sixth','sixth.txt'),('follow','follow.txt'),('compare','comparison.txt'),
           ('attack','baseline.txt'),('outside','outside.txt'),('flexible/enumerate_keys',None),('flexible/extend',None),
           ('homophones/test_keys','homophones/output.txt'),('context/check_context','context/results.txt')]:
        run(path,expected)
    run('attack','expanded.txt',('../../data/ref/latin.txt',))
    new=snapshot()
    assert before==new, [str(k) for k in before if before[k]!=new.get(k)]
    assert len(table('flexible/keys'))==10
    assert max(int(row['types']) for row in table('flexible/extensions'))==28
    assert len(table('columns'))==33 and sum(int(r['occurrences']) for r in table('columns'))==2115
    assert len(table('five'))==14 and sum(int(r['total']) for r in table('five'))==1706
    assert len(table('follow'))==16 and all(r['merged']=='True' and int(r['eeo'])==0 for r in table('follow'))
    assert max(int(r['hits']) for r in table('distinct'))==7
    print('Verified',len(new),'files')
if __name__=='__main__':main()
