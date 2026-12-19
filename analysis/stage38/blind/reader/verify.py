"""Verification without keys. Invoke from the reader directory."""
import csv
from collections import defaultdict
from solo import predict, ROOT

def read(name):
    with (ROOT/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

data=read('../hide/samples.tsv')
books=defaultdict(list)
for r in data:
    books[r['book']].append(r)
expected={(r['book'],r['page']) for r in data if r['label']=='?'}
columns='book page guess score valid code'.split()
for fname in ['guesses.tsv','solo.tsv']:
    rows=read(fname)
    assert len(rows)==len(expected)==969
    assert {(r['book'],r['page']) for r in rows}==expected
    for b in books:
        sub=[r for r in rows if r['book']==b]
        assert len({(r['valid'],r['code']) for r in sub})==1
    for r in rows:
        assert list(r)==columns
        assert all(r[k] in ('0','1') for k in ['guess','valid','code'])
        assert 0<=float(r['score'])<=1
        assert int(r['guess'])==int(float(r['score'])>=.5)
    print(fname,'covers all',len(rows),'unlabelled pages, strict schema OK')

# Each solo forecast must reproduce with only its own book and its own page.
reference={(r['book'],r['page']):tuple(r[k] for k in columns) for r in rows}
for b,entries in books.items():
    isolate,info=predict(entries)
    for r in isolate:
        assert tuple(map(str,r))==reference[r[:2]]
    one=[r for r in entries if r['label']!='?']+[next(r for r in entries if r['label']=='?')]
    subset,check=predict(one)
    assert subset==isolate[:1] and info==check
print('Solo: all books reproduced separately, one withheld page per book also matched')

# Minimal checks for a changed alphabet, reversed code, absent code, and new source.
for flip in (0,1):
    for alpha,beta in [('qwerty','asdfgh'),('zzzxxz','xzzxxz')]:
        case=[dict(book='new',group=str(j//4),page=str(j),label=str(j%2^flip),
                   text='aa bb '+(alpha if j%2 else beta)) for j in range(80)]
        case.extend(dict(book='new',group='hold',page='p'+str(j),label='?',text=s)
                    for j,s in enumerate([alpha,beta,'no cue']))
        out,info=predict(case)
        assert info[:2]==[1,1]
        assert [x[2] for x in out[:2]]==[1^flip,flip]
        assert float(out[-1][3])==.5
        for r in case:
            r['text']='other same text'
        out,info=predict(case)
        assert info[:2]==[0,0] and all(float(x[3])==.5 for x in out)
print('Solo: new vocabulary, switched meanings, absent marker and null checks OK')
