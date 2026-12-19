"""Audit integrity and test long verbatim overlaps with existing material."""
import csv, hashlib, json, re, unicodedata
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
def rows(name):
    with (HERE/name).open(encoding='utf-8') as f:
        yield from csv.DictReader(f, delimiter='\t')
def sha(body):
    return hashlib.sha256(body).hexdigest()
for row in rows('sources.tsv'):
    assert sha((HERE/'raw'/row['file']).read_bytes())==row['sha256']
data = [json.loads(line) for line in (HERE/'books.jsonl').read_text().splitlines()]
assert len(data)==len({b['id'] for b in data})==13
assert set(b['lang'] for b in data)=={'latin','italian','german','english','french'}
for b, row in zip(data, rows('stats.tsv'),strict=True):
    s=b['text']
    assert sha(s.encode())==row['sha256_utf8_text'] and b['id']==row['id']
    assert int(row['letters'])==sum(map(str.isalpha,s))
    assert int(row['words'])==len(s.split()) - s.count('#')
    assert all(w.isalpha() or w=='#' for w in s.split())
    assert re.fullmatch('[a-z0-9_]+',b['id'])
    assert ' # #' not in s and not s.startswith('#') and not s.endswith('#')
sidrach=next(b['text'] for b in data if b['id']=='sidrach').split('#')
for nums,abc in [(sidrach[850].rsplit('punti',1)[1].split(),sidrach[851].split()),
                 (sidrach[868].split()[:24],sidrach[868].split()[24:])]:
    assert len(abc)==22 and all(len(w)==1 for w in abc)
    assert len(nums)==24 and all(re.fullmatch('[IVXL]+',w) for w in nums)
def latin(s):
    s=s.lower().replace('ß','ss').replace('æ','ae').replace('œ','oe').replace('ſ','s')
    return re.sub('[^a-z]','',unicodedata.normalize('NFKD',s)).replace('v','u').replace('j','i').encode()

# Any common substring of >= 119 letters includes one of these 96-letter probes.
probes=defaultdict(set)
locs={}
for b in data:
    for n,block in enumerate(b['text'].split('#')):
        plain=latin(block)
        locs[b['id'],n]=plain
        for i in range(0,len(plain)-95,24):
            probes[plain[i:i+96]].add((b['id'],n,i))
old=[PROJECT/'analysis/delta63/corpus/book.txt',*sorted((PROJECT/'data/ref').rglob('*.txt'))]
counts=defaultdict(set)
for f in old:
    s=latin(f.read_text())
    for i in range(len(s)-95):
        probe=s[i:i+96]
        if probe in probes:
            for book,_,_ in probes[probe]:
                counts[str(f.relative_to(PROJECT)),book].add(probe)
print('Integrity OK, books',len(data),'distinct probes',len(probes),'earlier files',len(old))
print('Matching probes by source', {k:len(v) for k,v in counts.items()})
print('SHA256',sha((HERE/'books.jsonl').read_bytes()))

matches=set()
catalog=PROJECT/'analysis/delta63/out/catalog.tsv'
with catalog.open() as f, old[0].open() as g:
    for row,line in zip(csv.DictReader(f,delimiter='\t'),g,strict=True):
        s=latin(line)
        for i in range(len(s)-95):
            p=s[i:i+96]
            if p not in probes: continue
            for book,n,h in probes[p]:
                t=locs[book,n]
                l,r=0,96
                while h+l>0 and i+l>0 and t[h+l-1]==s[i+l-1]:l-=1
                while h+r<len(t) and i+r<len(s) and t[h+r]==s[i+r]:r+=1
                matches.add((book,n,h+l,r-l,row['source'],i+l))
header = 'id segment start letters previous previous_start'.split()
with (HERE/'overlap.tsv').open('w',newline='') as out:
    table=csv.writer(out,delimiter='\t',lineterminator='\n')
    table.writerow(header)
    table.writerows(sorted(matches))
