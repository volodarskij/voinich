"""Follow-up to one six-word match. Simulate the same choice among two readings."""
from east import cleaned
from anagram import *
import math
def units(w,n):
    if w=='|':return None
    if n==0:return w
    if n==1:return compact(w)
    return tuple(re.findall('i{1,3}n|ee+|.',compact(w)))

def allkeys(books):
    w=next(r.words for r in old.iv.read('IT') if r.name=='f111r.13')[-7:]+[next(r.words for r in old.iv.read('IT') if r.name=='f111r.14')[0]]
    ms=[units(x,2) for x in w]
    ref=books['1KI']
    j,=[i for i in range(len(ref)-5) if ref[i:i+6]=='עשה ובית השנ אשר בנה וכל'.split()]
    before=ref[j-1:j+7]
    assert sig(ms[1:7])==sig(before[1:7]) and sig(ms[:7])!=sig(before[:7]) and sig(ms[1:])!=sig(before[1:])
    def classes(seq):
        d=defaultdict(list)
        for c in sorted(set(itertools.chain(*seq))):
            d[tuple(w.count(c) for w in seq)].append(c)
        return d
    u=classes(ms[1:7]);a=classes(before[1:7])
    order=list(itertools.chain(*u.values()))
    rows=[]
    for perms in itertools.product(*(itertools.permutations(a[k]) for k in u)):
        key=dict(zip(order,itertools.chain(*perms)))
        mapped=[''.join(key[x] for x in word) for word in ms]
        check=[Counter(s)==Counter(t) for s,t in zip(mapped,before)]
        assert check==[False]+[True]*6+[False]
        rows.append((j,' '.join('='.join(t) for t in key.items()),' '.join(mapped),' '.join(before),int(check[0]),int(check[-1])))
    write('six_keys.tsv',rows,'start mapping images expected left right')
    print('Keys',len(rows),'left/right',sum(r[-2]+r[-1] for r in rows),flush=True)

def clean():
    books=cleaned()
    allkeys(books)
    idx=defaultdict(list)
    for k,words in books.items():
        for i in range(len(words)-3):
            idx[sig(words[i:i+4])].append((k,i))
    totals=Counter()
    for v,p,m,j,words in query(books):
        if v=='trial':continue
        for i in range(len(words)-3):
            block=words[i:i+4]
            if None in block:continue
            for k,t in idx.get(sig(block),()):
                ref=books[k]
                totals[v,4]+=1
                for l in range(5,13):
                    if i+l>len(words) or t+l>len(ref) or not words[i+l-1] or sig(words[i:i+l])!=sig(ref[t:t+l]):break
                    totals[v,l]+=1
    write('six_clean.tsv',[(v,*[totals[v,l] for l in range(4,13)]) for v in ['ZL','IT','shuffle']],'edition n4 n5 n6 n7 n8 n9 n10 n11 n12')
    print((OUT/'six_clean.tsv').read_text(),flush=True)
def replicate():
    idx=set()
    for words in cleaned().values():
        for i in range(len(words)-5):idx.add(sig(words[i:i+6]))
    def trials(name):
        data=[[[tuple(units(w,n) for n in range(3)) for w in row] for row in rows] for p,rows,wide in real(name) if not wide]
        for j in range(40):
            rng=random.Random(222857+j)
            count=0
            for item in data:
                l=[]
                for row in item:
                    section=row[:]
                    if j:rng.shuffle(section)
                    l.extend(section)
                for words in zip(*l):
                    for i in range(len(words)-5):
                        block=words[i:i+6]
                        if None in block:continue
                        count+=int(sig(block) in idx)+int(sig(block[::-1]) in idx)
            yield count
    output=[]
    for j,(a,b) in enumerate(zip(trials('ZL'),trials('IT'))):
        output.append((j,a,b,max(a,b)))
        if j%5==0:print(output[-1],flush=True)
    write('six_shuffle.tsv',output,'run ZL IT max')
    print('At least one',sum(c>0 for j,a,b,c in output[1:]),flush=True)
if __name__=='__main__':clean();replicate()
