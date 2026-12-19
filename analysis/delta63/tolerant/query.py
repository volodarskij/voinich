"""Small, interpretable family including all three vertically differenced variants."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'chant'))
from search import *
from paths import compact
D=Path(__file__).resolve().parent
def library():
    lib=dict(zip((r['source'] for r in read_tsv(OUT/'catalog.tsv')),(ROOT/'corpus/book.txt').read_text().splitlines()))
    lib.update(load_bank())
    return lib
def queries(versions):
    for v in versions:
        pgs=pages(v) if not v.startswith('mix') else pages('ZL',int(v[-1]))
        for combine in (0,1):
            data={p:[(a,[compact(w) if combine else w for w in l]) for a,l in seq] for p,seq in pgs.items()}
            for method in ('direct','paired','other','all'):
                for trim in (('suffix',) if method=='direct' else ('suffix','both')):
                    for p,s,loc in lines(data=data,method=method,trim=trim):
                        if len(s)<34:continue
                        for seq,ls,d in ((s[::-1],loc[::-1],1),(s,loc,-1)):
                            yield (v,p,combine,method,trim,d,ls[0],ls[-1]),seq,ls
def save_queries(versions,stem):
    ref=[];dedup={};seqs=[]
    for row,s,ls in queries(versions):
        k=dedup.setdefault(s,len(dedup))
        if k==len(seqs):seqs.append(s)
        ref.append((k,*row,len(s)))
    seqfile(D/(stem+'.txt'),seqs)
    tsv(D/(stem+'_query.tsv'),'row version page joined method trim direction first last length',ref)
    print(stem,len(ref),len(seqs),sum(map(len,seqs)),flush=True)
def bankout():
    books=library()
    seqfile(D/'references.txt',books.values())
    tsv(D/'book.tsv','id name length',[(i,x,len(y)) for i,(x,y) in enumerate(books.items())])
    print(len(books),sum(map(len,books.values())),flush=True)
if __name__=='__main__':
    bankout()
    save_queries(('IT','ZL','IT+','ZL+'),'plain')
    save_queries(('mix1','mix2','mix3'),'shuffled')
