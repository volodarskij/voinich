"""Reproducible offline lookup for all bounded 13-character proposals.
Compute independently from word offsets, not from letter-search hits.
"""
from collections import defaultdict, Counter
from hashlib import sha256
import csv
from extend import BASE, prepared, parts, read, Letters, join, WORDS, table
from venus import fail_after


def scan():
    records=list(prepared())
    order=read('ZL')
    first=order['f84r.22'][1]
    related=order['f84r.15'][1]
    assert len(first)==13 and len(set(first))==12 and first[6]==first[7]
    continuation=[(f'f84r.{no}',n,w) for no in range(23,27)
                  for n,w in enumerate(order[f'f84r.{no}'][1],1)]
    lt=Letters(list(parts(records,'letter')),1)
    linked=Counter(j for i,j,key in join([related,first],lt))
    out=[];counts=Counter();examples=[];hist=Counter()
    for b,(cat,k,start,toks) in enumerate(parts(records,'word')):
        text=''.join(toks)
        assert lt.book[b]==(cat,k,start,len(text))
        cuts=[0]
        for w in toks:cuts.append(cuts[-1]+len(w))
        available=set(cuts)
        for word_i,i in enumerate(cuts[:-1],start):
            if i+13 not in available or text[i+6]!=text[i+7]:continue
            val=text[i:i+13]
            mapping=dict(zip(first,val))
            assert all(mapping[t]==v for t,v in zip(first,val))
            fingerprint=sha256(val.encode('utf8')).hexdigest()
            nclass=len(set(mapping[w] for w in WORDS))
            n15=linked[lt.offset[b]+i]
            suffix=text[i+13:i+13+len(continuation)]
            d,tag,pos,group,req,actual=fail_after(mapping,suffix,continuation)
            assert d==0 or d<=len(continuation)
            assert d!=0 or len(suffix)==len(continuation)
            n=d-1 if d else len(continuation)
            reason='end' if actual=='#' else 'mismatch' if d else 'success'
            row=[fingerprint,cat,k,word_i,start,i+1,nclass,n15,n,reason,tag,pos,group,req,actual,suffix[:1] or '#']
            out.append(row)
            hist[reason,n,nclass==5]+=1
            if n>9 and reason=='mismatch':examples.append((n,val,cat,k,word_i,tag,pos,group,req,actual,n15))
            counts[val]+=1
    assert len(out)==8984 and sum(r[6]==5 for r in out)==5017
    assert len(counts)==7629 and sum(bool(r[7]) for r in out)==10
    assert len({r[0] for r in out})==len(counts)
    table('reader_keys.tsv','sha256 collection source word_start run word_char distinct5 compatible15 valid_next reason first_line first_slot group required found next',out)
    table('reader_stop.tsv','reason valid_next five n',([*k,v] for k,v in sorted(hist.items())))
    print('Bounded positions',len(out),'strings',len(counts),'top count',max(counts.values()))
    print('Stops',sorted(hist.items())[-9:])
    print('Longest complete transfers',sorted(examples,reverse=True)[:6])
    print('First dar works',sum(row[8]>0 for row in out),'also independent f84r.15',sum(row[8]>0 and row[7]>0 for row in out))
    return out


if __name__=='__main__':scan()
