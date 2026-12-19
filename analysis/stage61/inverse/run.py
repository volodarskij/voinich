"""Run from this directory. Standard library only, C++ executable ./search."""
import collections as co
import csv
import hashlib
import itertools as it
import json
import math
import os
import random
import re
import subprocess
import unicodedata
from pathlib import Path

K = 29
P = Path('../../open56/data.json')
M = Path('../../stage31/historical/articles.json')
L = Path('../../../data/ref/latin.txt')
I = Path('../../../data/ref/italian.txt')


def rows(part):
    return [(line, [None if '?' in w else tuple(re.findall(
        r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.', w)) for w in words])
        for par in part for line, words in par.items()]


def flat(lines):
    return [w for _, line in lines for w in line if w]


def text(lang):
    def words(s):
        s = ''.join(c for c in unicodedata.normalize('NFKD', s.lower())
                    if not unicodedata.combining(c))
        if lang == 'la':
            s = s.replace('j', 'i').replace('v', 'u')
        return re.findall('[a-z]+', s)
    if lang == 'la':
        sample = words(' '.join(d['text'] for d in json.loads(M.read_text())))
        # Only the three Caesar books in the file, omit site headers, Cicero and Seneca
        books = L.read_text().split(' Caesar The Latin Library')[:3]
        extra = [words(re.split(r'\[\s*1\s*\]', b, maxsplit=1)[1]) for b in books]
    else:
        s = I.read_text()
        s = s[s.index('Nel mezzo del cammin'):s.index('*** END OF')]
        s = re.sub(r'(?im)^[ \t]*(?:canto [ivxlc]+\.?|purgatorio|paradiso)[ \t]*$', '', s)
        sample = words(s)
        extra = []
    return sample[:9078], [sample[9078:]] + extra


def replace(w, pair):
    n = 0
    out = []
    while n < len(w):
        if w[n:n+2] == pair:
            out.append(''.join(pair))
            n += 2
        else:
            out.append(w[n])
            n += 1
    return tuple(out)


def model(corpus):
    d = co.Counter(tuple(w) for w in corpus)
    alphabet = sorted(set(''.join(corpus)))
    rules = []
    while len(alphabet) < K:
        pairs = co.Counter()
        for w, c in d.items():
            for ab in zip(w, w[1:]):
                pairs[ab] += c
        ab = min(pairs, key=lambda x: (-pairs[x], x))
        assert ''.join(ab) not in alphabet
        rules.append(ab)
        alphabet.append(''.join(ab))
        d = {replace(w, ab): c for w, c in d.items()}
    assert len(alphabet) == K

    def tokenize(w):
        t = tuple(w)
        for ab in rules:
            t = replace(t, ab)
        return t
    return alphabet, rules, tokenize


def grams(seq, alphabet):
    index = {x:i for i, x in enumerate(alphabet)}
    triples = co.Counter()
    for word in seq:
        v = [K,K] + [index[x] for x in word] + [K]
        triples.update(zip(v, v[1:], v[2:]))
    return triples


def lm(seq, alphabet):
    g = grams(seq, alphabet)
    u, b, h = co.Counter(), co.Counter(), co.Counter()
    for (x,y,z), n in g.items():
        u[z] += n
        b[y,z] += n
        h[x,y] += n
    total = sum(u.values())
    prev = {y:sum(b[y,z] for z in range(K+1)) for y in range(K+1)}
    for x,y,z in it.product(range(K+1), repeat=3):
        q = (u[z]+.5)/(total+(K+1)*.5)
        q = (b[y,z]+10*q)/(prev[y]+10)
        yield math.log((g[x,y,z]+5*q)/(h[x,y]+5))


def solve(language_model, train, abc, out):
    counts = grams(train, abc)
    payload = language_model + ''.join(f'{a} {b} {c} {n}\n'
                                       for (a,b,c),n in sorted(counts.items()))
    run = subprocess.run([os.environ.get('INVERSE_EXE','./search')], input=payload, text=True,
                         check=True, stdout=subprocess.PIPE)
    out.write_text(run.stdout)
    trials = [(float(s),tuple(map(int, key)))
              for s,*key in map(str.split,run.stdout.splitlines())]
    assert all(sorted(k)==list(range(K)) for _,k in trials)
    return max(trials)[1]


def substitute(data, lookup):
    return [[(addr,[None if w is None else lookup[w] for w in line])
             for addr,line in lines] for lines in data]


def null(data):
    rng = random.Random(612)
    conversion = {}
    train, test = map(lambda x:set(flat(x)),data)
    for subset in (train, test-train):
        for size, group in it.groupby(sorted(subset,key=lambda w:(len(w),w)),key=len):
            types = list(group)
            cols = [list(c) for c in zip(*types)]
            for col in cols:
                rng.shuffle(col)
            conversion.update(zip(types,zip(*cols)))
    return substitute(data,conversion)


def control(data, plain, alphabet, abc, tokenize):
    rng = random.Random(613)
    cipher = rng.sample(abc,len(abc))
    enc = dict(zip(alphabet,cipher))
    encrypted = iter([tuple(enc.get(c,'!') for c in tokenize(w)) for w in plain])
    result = [[(addr,[next(encrypted) if w else None for w in line])
               for addr,line in lines] for lines in data]
    return result, dict(zip(cipher,alphabet))


def order(lines, reference):
    rng = random.Random(614)
    groups = []
    for _, line in lines:
        for keep,block in it.groupby(line,key=lambda w:w is not None):
            if keep:
                a = list(block)
                if len(a)>1:
                    groups.append(a)
    n = sum(len(a)-1 for a in groups)
    def score():
        return sum(pair in reference for a in groups for pair in zip(a,a[1:]))
    observed = score()
    permutations = []
    for i in range(999):
        for a in groups:
            rng.shuffle(a)
        permutations.append(score())
    return n,observed,sum(permutations)/999,(1+sum(s>=observed for s in permutations))/1000


def evaluate(data, key, tokenize, dictionary, pairs, plain=None, output=None):
    train,test = data
    words = flat(test)
    new = {w for w in set(words)-set(flat(train)) if len(w)>=4}
    decoded = {w:tuple(key.get(c,'?') for c in w) for w in set(words)}
    raw = {w:''.join(t) for w,t in decoded.items()}
    back = {w:'?' not in raw[w] and tokenize(raw[w])==t for w,t in decoded.items()}
    exact = {w:back[w] and raw[w] in dictionary for w in raw}
    valid = {w:raw[w] if back[w] else '#' for w in raw}
    lines = substitute([test],valid)[0]
    n,hit,mean,p = order(lines,pairs)
    if output:
        with output.open('w') as stream:
            print('line','eva','candidate','status',sep='\t',file=stream)
            for k,line in test:
                print(k, ' '.join(''.join(w) if w else '?' for w in line),
                      ' '.join(raw[w] if w else '?' for w in line),
                      ''.join('?' if not w or '?' in raw[w] else '+' if exact[w]
                              else '-' if back[w] else '!' for w in line),
                      sep='\t',file=stream)
    return dict(words=len(words),known=sum(exact[w] for w in words),
                new_long=len(new),new_known=sum(exact[w] for w in new),
                parsed=sum(back[w] for w in words),
                exact_plain=sum(back[w] and raw[w]==v for w,v in zip(words,plain[1662:]))
                    if plain else '',
                pairs=n,pair_hits=hit,null_mean=round(mean,3),p=p)


def main():
    data=list(map(rows,json.loads(P.read_text())))
    assert list(map(lambda x:len(flat(x)),data))==[1662,7416]
    abc=sorted(set(it.chain.from_iterable(flat(data[0]))))
    assert len(abc)==K
    negative=null(data)
    scores=[]
    for lang in ['la','it']:
        plain, books=text(lang)
        corpus=list(it.chain.from_iterable(books))
        pairs={edge for book in books for edge in zip(book,book[1:])}
        alphabet,rules,tokenize=model(corpus)
        artificial,truth=control(data,plain,alphabet,abc,tokenize)
        print(lang,len(corpus),len(set(corpus)),len(pairs),alphabet,flush=True)
        language_model=' '.join(map(str,lm(map(tokenize,corpus),alphabet)))+'\n'
        export=dict(alphabet=alphabet,order=abc,rules=rules,truth=truth,
                    source_words=len(corpus),dictionary=len(set(corpus)),pairs=len(pairs))
        for name,case in [('positive',artificial),('negative',negative),('ms',data)]:
            seq=flat(case[0])
            assert all(c in abc for w in seq for c in w)
            perm=solve(language_model,seq,abc,Path(lang+'_'+name+'.txt'))
            key={a:alphabet[b] for a,b in zip(abc,perm)}
            export[name]=key
            res=evaluate(case,key,tokenize,set(corpus),pairs,
                plain if name=='positive' else None,
                Path(lang+'_candidates.tsv') if name=='ms' else None)
            print(name,res,flush=True)
            scores.append(dict(lang=lang,case=name,**res))
        Path(lang+'_keys.json').write_text(json.dumps(export,indent=2)+'\n')
    with open('scores.tsv','w') as stream:
        writer=csv.DictWriter(stream,fieldnames=scores[0],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(scores)
    with open('inputs.sha256','w') as stream:
        for file in (P,M,L,I):
            print(hashlib.sha256(file.read_bytes()).hexdigest(),str(file),sep='  ',file=stream)


if __name__=='__main__':
    main()
