"""Exact test for literal text reuse under one common permutation per window."""
from run import *


def signature(block):
    codes = {}
    out = bytearray()
    for word in block:
        for glyph in word:
            out.append(codes.setdefault(glyph, len(codes)+1))
        out.append(0)
    return bytes(out) if len(codes)<=K else None


def windows(seq, width):
    for i in range(len(seq)+1-width):
        yield i,seq[i:i+width]


def segments(original, case):
    for source, encrypted in zip(original,case):
        by_id = dict(encrypted)
        for record in source:
            words = [(f'{k}.{i}',w) for k in record for i,w in enumerate(by_id[k],1)]
            for keep,block in it.groupby(words,lambda kw:kw[1] is not None):
                if keep:
                    yield tuple(zip(*block))


def compare(lang, books, names, original, cases, tokenize):
    sources = [list(map(tokenize,book)) for book in books]
    results = []
    active = dict(cases)
    for n in range(1,11):
        # Only index signatures requested by each corpus, then scan every source.
        rows = {}
        wanted = set()
        for name, case in active.items():
            items = {}
            total = 0
            counts = co.Counter()
            for addresses, seq in segments(original, case):
                for i, words in windows(seq,n):
                    total += 1
                    sig = signature(words)
                    if sig:
                        counts[sig] += 1
                        items.setdefault(sig,(addresses[i],words))
                        wanted.add(sig)
            rows[name] = (total,counts,items)
        ref = co.Counter()
        examples = {}
        for title,book,source in zip(names,books,sources):
            for i,words in windows(source,n):
                s = signature(words)
                if s in wanted:
                    ref[s] += 1
                    examples.setdefault(s,(title,i+1,' '.join(book[i:i+n]),words))
        for name, (total,counts,items) in rows.items():
            matches = sum(counts[s] for s in ref if s in counts)
            pairs = sum(counts[s]*ref[s] for s in ref if s in counts)
            example = ['']*5
            if matches:
                sig = next(s for s in items if s in ref)
                addr,words = items[sig]
                book,pos,phrase,source = examples[sig]
                pairs_key = [(c,p) for w,v in zip(words,source) for c,p in zip(w,v)]
                key = dict(pairs_key)
                assert len(key)==len(set(key.values()))<=K
                assert all(tuple(key[c] for c in w)==v for w,v in zip(words,source))
                if name=='ms':
                    example = [addr,' '.join(''.join(w) for w in words),
                               book,pos,phrase]
            else:
                del active[name]
            results.append([lang,name,n,total,matches,pairs]+example)
        if not active:
            break
    return results


def main():
    original = json.loads(P.read_text())
    data=list(map(rows,original))
    abc=sorted(set(it.chain.from_iterable(flat(data[0]))))
    with open('exact.tsv','w') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow(['lang','case','width','windows','matched','pairs','address',
                         'example','source','position','phrase'])
        for lang in ['la','it']:
            plain, books = text(lang)
            alphabet,rules,tokenize=model(list(it.chain.from_iterable(books)))
            artificial,truth=control(data,plain,alphabet,abc,tokenize)
            books[0]=plain+books[0]
            names=['Macer','Caesar1','Caesar2','Caesar3'] if lang=='la' else ['Dante']
            cases={'ms':data,'negative':null(data),'positive':artificial}
            output=compare(lang,books,names,original,cases,tokenize)
            writer.writerows(output)
            assert all(t[3]==t[4] for t in output if t[1]=='positive')


if __name__=='__main__':
    main()
