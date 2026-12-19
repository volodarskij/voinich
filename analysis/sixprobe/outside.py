"""Frozen keys on words on other leaves. No adjustment of the unused signs."""
import re
from grid import check, LEX, ROOT, json, Counter, csv, load
from report import tsv
from compare import folio

def main():
    bank,_=load()
    books=list(bank.values())+[re.findall('[a-z]+',check.normalize((ROOT/'../../data/ref/latin.txt').read_text()))]
    lat=Counter(w for b in books for w in b)
    ms=json.loads((LEX / check.P).read_text())
    skip={folio(addr) for group in ms for paragraph in group for addr in paragraph}
    seen={w for part in ms for w in check.flat(check.rows(part))}
    key=dict(q='d',o='i',k='c',e='e',ee='a',d='n',y='t',a='u',r='nt',t='er',iin='m')
    other=[(r['id'],{s:r[s] for s in key}) for r in csv.DictReader((ROOT/'flexible/keys.tsv').open(),delimiter='\t')]
    seven='qokeedy qokedy oteedy qokar qotaiin qokey qokeey'.split()
    def parse(w):
        return tuple(re.findall(r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.',w))
    def dec(w,k=key):
        return ''.join(k[t] for t in w)
    assert all(dec(parse(w)) in lat for w in seven)
    print('form Latin previously extra')
    for w in seven:
        v=dec(parse(w))
        print(w,v,lat[v]-books[-1].count(v),books[-1].count(v))
    # Positive check of code for synthetic words restricted to the same 11 outputs.
    inv={v:k for k,v in key.items()}
    codes=sorted(inv,key=lambda x:-len(x))
    valid=0
    for v in lat:
        parts=re.findall('|'.join(codes),v)
        if ''.join(parts)==v and len(parts)>=4:
            assert dec([inv[x] for x in parts])==v
            valid+=1
    print('round trip (known key)',valid)
    pairs=Counter((x,y) for book in books for x,y in zip(book,book[1:]))
    result=[]
    misses=[]
    for src in ('ZL','IT'):
        data=Counter()
        adj=Counter()
        for row in check.c.iv.read(src):
            if not row.kind.startswith('P') or folio(row.p) in skip:continue
            for w in row.words:
                seq=parse(w)
                if len(seq)>=4 and set(seq)<=key.keys() and seq not in seen:
                    data[seq]+=1
            for u,v in zip(row.words,row.words[1:]):
                if u in seven and v in seven:adj[dec(parse(u)),dec(parse(v))]+=1
        print(src,'adjacent among 7',sum(adj.values()),'attested',sum(n for pair,n in adj.items() if pairs[pair]))
        for label,k in [('dicant',key)]+other:
            good=[w for w in data if dec(w,k) in lat]
            r=(src,label,len(good),len(data),sum(data[w] for w in good),sum(data.values()))
            result.append(r)
            if label in ('dicant','3'):print(*r)
        for w,n in data.most_common():
            misses.append((src,check.name(w),n,dec(w),lat[dec(w)]))
    tsv('outside.tsv','version key type_hits types token_hits tokens',result)
    tsv('other_words.tsv','version form occurrences reading latin_count',misses)
if __name__=='__main__':main()
