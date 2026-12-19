"""Word anagrams under one substitution. Exact test by column multisets."""
from bank import *
from paths import compact,real
import random,itertools,zipfile
from collections import defaultdict, Counter

def hebrew():
    with zipfile.ZipFile(D/'source/hebwlc_vpl.zip') as archive:
        lines=archive.read('hebwlc_vpl.txt').decode('utf8').splitlines()
    books=defaultdict(list)
    for line in lines:
        k,v,s=line.split(' ',2)
        assert re.fullmatch('[0-9]+:[0-9]+',v)
        s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c))
        books[k].extend(re.findall('[א-ת]+',s.translate(str.maketrans('ךםןףץ','כמנפצ'))))
    assert len(books)==39 and len(lines)==23213
    return books

def west():
    with patch.object(old,'save'):
        lib=old.historic()
    s=(old.PROJECT/'data/ref/italian.txt').read_text()
    s=s[s.index('Nel mezzo del cammin'):s.index('*** END OF')]
    s=re.sub(r'(?im)^[ \t]*(?:canto [ivxlc]+\.?|purgatorio|paradiso)[ \t]*$','',s)
    lib['Dante']=old.tokens(s)
    for name,url in titles():
        raw=(D/'source'/(name+'.html')).read_text()
        x=raw.split('id="mw-content-text"')[1].split('<!--')[0]
        paragraphs=re.findall('<p(?: [^>]*)?>(.*?)</p>',x,re.S)
        s=html.unescape(re.sub('<[^>]+>',' ',' '.join(paragraphs))).lower()
        lib[name]=old.tokens(s.replace('æ','ae').replace('œ','oe'))
    return {k:list(stream.alphabetic(l,k!='Dante')) for k,l in lib.items()}

def sig(block):
    counts={}
    for j,w in enumerate(block):
        unit=1<<(8*j)
        for c in w:counts[c]=counts.get(c,0)+unit
    return tuple(sorted(counts.values()))

def query(lib):
    rng=random.Random(6062)
    for i in range(100):
        name=rng.choice(sorted(lib))
        j=rng.randrange(len(lib[name])-11)
        alphabet=sorted(set(''.join(lib[name][j:j+12])))
        key=dict(zip(alphabet,rng.sample(list('abcdefghijklmnopqrstuvwxyz'),len(alphabet))))
        yield 'trial',name,'test',j,[''.join(key[c] for c in rng.sample(w,len(w))) for w in lib[name][j:j+12]]
    for v in ['ZL','IT','shuffle']:
        for p,lines,wide in real('IT' if v=='IT' else 'ZL',v=='shuffle'):
            if wide:continue
            groups=list(itertools.chain.from_iterable(lines))
            for n in range(3):
                words=[w if not n else compact(w) for w in groups]
                if n==2:words=[tuple(re.findall('i{1,3}n|ee+|.',w)) for w in words]
                # Mark invalid groups with None for all unit choices
                words=[u if w!='|' else None for w,u in zip(groups,words)]
                for order,d in [('+',1),('-',-1)]:yield v,p,str(n)+order,0,words[::d]

def scan():
    heb=hebrew()
    query_index=defaultdict(list)
    stats=Counter();seen=set()
    for v,p,mode,ref,w in query(heb):
        assert max(len(t) for t in w if t)<256
        for j in range(len(w)-3):
            block=w[j:j+4]
            if None in block:continue
            stats[v,mode]+=1
            query_index[sig(block)].append((v,p,mode,j,w,ref))
    by=Counter(); longest=defaultdict(list);samples=[];matches=[];coverage=[]
    for group,books in [('hebrew',heb),('west',west())]:
        for name,words in books.items():
            assert max(map(len,words))<256
            n4=0
            for i in range(len(words)-3):
                block=words[i:i+4]
                if '#' in block:continue
                n4+=1
                for v,p,m,j,w,ref in query_index.get(sig(block),()):
                    k=4
                    while j+k<len(w) and i+k<len(words) and w[j+k] and words[i+k]!='#':
                        if sig(w[j:j+k+1])!=sig(words[i:i+k+1]):break
                        k+=1
                    for a in range(4,min(k,12)+1):by[group,v,a]+=1
                    if v=='trial' and j==0 and p==name and i==ref and k==12 and group=='hebrew':
                        samples.append((name,i,' '.join(w),' '.join(words[i:i+12])))
                    if v=='trial':continue
                    key=group,v
                    if longest[key] and longest[key][0][2]>k and k<12:continue
                    def render(l):return ' '.join(''.join(z) if z else '?' for z in l)
                    row=(group,v,k,p,m,j,name,i,render(w[j:j+k]),render(words[i:i+k]),render(w[j+k:j+k+1]),render(words[i+k:i+k+1]))
                    if k>=12:matches.append(row)
                    if longest[key] and longest[key][0][2]<k:longest[key]=[]
                    if len(longest[key])<25 and (not longest[key] or longest[key][0][2]==k):longest[key].append(row)
            coverage.append((group,name,len(words),n4))
    write('anagram_source.tsv',coverage,'group source words windows4')
    write('anagram_query.tsv',[(v,m,c) for (v,m),c in sorted(stats.items())],'version mode windows4')
    write('anagram_counts.tsv',[(g,v,*[by[g,v,k] for k in range(4,13)]) for g in ('hebrew','west') for v in ('ZL','IT','shuffle','trial')],'group version n4 n5 n6 n7 n8 n9 n10 n11 n12')
    write('anagram_check.tsv',samples,'source pos encoded plain')
    write('anagram_examples.tsv',sorted(set(itertools.chain(matches,*longest.values()))),'group version length page mode from source offset ms sample next_ms next_sample')
    print((OUT/'anagram_counts.tsv').read_text())
    print('Positive controls:',len(samples),len(set(samples)))
    assert len(samples)==len(set(samples))==100
if __name__=='__main__':scan()
