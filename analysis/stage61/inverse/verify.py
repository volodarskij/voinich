"""Recompute the nontrivial exact-match exclusions using last-occurrence distances."""
from run import *


def distances(words):
    prev = {}
    out = []
    for w in words:
        for glyph in w:
            pos = len(out)
            out.append(pos-prev[glyph] if glyph in prev else 0)
            prev[glyph] = pos
        out.append(-1)
    return tuple(out) if len(prev)<=29 else None


def msblocks(width):
    data=json.loads(P.read_text())
    for part in data:
        for par in part:
            block=[]
            for addr, line in rows([par]):
                for i,w in enumerate(line,1):
                    if not w:
                        block=[]
                        continue
                    block.append((f'{addr}.{i}',w))
                    if len(block)>=width:
                        yield block[-width][0],[w for _,w in block[-width:]]


def verify():
    tests=list(csv.DictReader(open('scores.tsv'),delimiter='\t'))
    for lang,width in [('la',4),('it',5),('it',6)]:
        plain,books=text(lang)
        abc,rules,tokenize=model(list(it.chain.from_iterable(books)))
        books[0]=plain+books[0]
        reference=co.Counter()
        for book in books:
            t=list(map(tokenize,book))
            reference.update(distances(t[i:i+width]) for i in range(len(t)-width+1))
        reference.pop(None,None)
        blocks=list(msblocks(width))
        hits=[(addr,reference[distances(w)]) for addr,w in blocks if distances(w) in reference]
        print(lang,width,len(blocks),hits)
        assert len(blocks)=={4:5908,5:5133,6:4472}[width]
        assert hits==([('f103v.23.2',1)] if width==5 else [])
        keys=json.loads(Path(lang+'_keys.json').read_text())
        for case in ('positive','negative','ms'):
            assert sorted(keys[case].values())==sorted(abc)
        key=keys['ms']
        test=list(csv.DictReader(open(lang+'_candidates.tsv'),delimiter='\t'))
        row=next(r for r in tests if r['lang']==lang and r['case']=='ms')
        assert sum(d['status'].count('+') for d in test)==int(row['known'])
        for d,(address,line) in zip(test,rows(json.loads(P.read_text())[1]),strict=True):
            assert d['line']==address
            assert d['candidate']==' '.join(''.join(key.get(c,'?') for c in w)
                                             if w else '?' for w in line)
    print('Checks passed')


if __name__=='__main__':
    verify()
