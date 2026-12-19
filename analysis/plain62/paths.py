"""Generate reading orders without seeing any candidate text."""
from itertools import chain,combinations,zip_longest,groupby
from collections import defaultdict, Counter
import re,random
from bank import old

def compact(w):
    # Upper-case ASCII placeholders are unit IDs, not inferred sound values.
    for s,k in zip(('cth','ckh','cph','cfh','ch','sh'), 'ABCDEF'):
        w=w.replace(s,k)
    return w

def one(w,i):
    return w[i] if -len(w)<=i<len(w) else ''

def vertical(rows):
    for right in [0,1]:
        ll=[line[::-1] if right else line for line in rows]
        for j in range(3):
            col=[l[j] for l in ll if len(l)>j]
            yield f'line.word{right}.{j}', ''.join(col)
            for k in (0,-1):
                yield f'line.at{right}.{j}.{k}', ''.join(one(w,k) for w in col)
        strings=[''.join(line)[::(-1 if right else 1)] for line in rows]
        for count in (1,2,3,4,5,8,12):
            yield f'line.slice{right}.{count}',''.join(t[:count] for t in strings)
        for k in range(1,9):
            yield f'line.letter{right}.{k}',''.join(one(t,k) for t in strings)
    for k in (0,1,-1,-2):
        yield f'line.corners{k}', ''.join(one(l[0],k)+one(l[-1],k) for l in rows)
    yield 'line.size',''.join(chr(33+len(l)%80) for l in rows)
    yield 'line.letters',''.join(chr(33+sum(map(len,l))%80) for l in rows)

def grid(rows):
    for code,lines in [('letters',[''.join(l) for l in rows]),('words',rows),
                       ('first',[''.join(w[0] for w in l) for l in rows]),
                       ('last',[''.join(w[-1] for w in l) for l in rows])]:
        for right in (0,1):
            aligned=[list(l[::-1] if right else l) for l in lines]
            for slope in (0,1,-1):
                cols=defaultdict(list)
                for i,l in enumerate(aligned):
                    for j,w in enumerate(l):cols[j+slope*i].append(w)
                for up in (0,1):
                    for snake in (0,1):
                        yield f'grid.{code}.{right}.{slope}.{up}.{snake}', ''.join(''.join(cols[j][::-1] if up^(snake&(i%2)) else cols[j]) for i,j in enumerate(sorted(cols)))
        for i in (0,1):
            yield f'snake.{code}.{i}',''.join(''.join(l[::-1] if (n+i)%2 else l) for n,l in enumerate(lines))

def wordpaths(rows):
    words=list(chain.from_iterable(rows))
    total=''.join(words)
    for i in (0,1,2,3,4,5,6,7,-1,-2,-3,-4,-5,-6,-7,-8):
        yield f'word.char{i}', ''.join(one(w,i) for w in words)
        if i in (0,1,2,3,-1,-2,-3,-4):
            yield f'word.wrap{i}', ''.join(w[i%len(w)] for w in words)
    for i in range(1,5):
        yield f'word.left{i}', ''.join(w[:i] for w in words)
        yield f'word.right{i}', ''.join(w[-i:] for w in words)
        yield f'word.dropLeft{i}', ''.join(w[i:] for w in words)
        yield f'word.dropRight{i}', ''.join(w[:-i] for w in words)
        yield f'word.inside{i}', ''.join(w[i:-i] for w in words)
        yield f'word.edges{i}', ''.join(w[:i]+w[-i:] for w in words)
    yield 'word.reverse',''.join(w[::-1] for w in words)
    yield 'word.length',''.join(chr(33+len(w)%80) for w in words)
    yield 'word.distinct',''.join(chr(33+len(set(w))%80) for w in words)
    yield 'word.new',''.join(''.join(dict.fromkeys(w)) for w in words)
    yield 'word.repeat',''.join(x for w in words for j,x in enumerate(w) if x in w[:j])
    yield 'word.unique',''.join(x for w in words for x in w if w.count(x)==1)
    yield 'word.double',''.join(x for w in words for x,y in zip(w,w[1:]) if x==y)
    yield 'word.undouble',''.join(re.sub(r'(.)\1+',r'\1',w) for w in words)
    yield 'word.firstOnly',''.join(dict.fromkeys(words))
    yield 'word.alternateReverse',''.join(w[::1 if i%2==0 else -1] for i,w in enumerate(words))
    for k in (0,1):
        yield f'word.middle{k}', ''.join(w[(len(w)-k)//2] for w in words)
        for idx,name in ((lambda i,w:i,'position'),(lambda i,w:len(w),'length'),
                         (lambda i,w:len(words[i-1]),'previous'),(lambda i,w:len(words[(i+1)%len(words)]),'next')):
            yield f'word.alt.{name}.{k}', ''.join(w[-1 if (k+idx(i,w))%2 else 0] for i,w in enumerate(words))
            yield f'word.walk.{name}.{k}', ''.join(w[(idx(i,w)-k)%len(w)] for i,w in enumerate(words))
            yield f'word.back.{name}.{k}', ''.join(w[-1-(idx(i,w)-k)%len(w)] for i,w in enumerate(words))
        yield f'line.alt.{k}', ''.join(w[-1 if (i+k)%2 else 0] for l in rows for i,w in enumerate(l))
        yield f'row.alt.{k}', ''.join(w[-1 if (i+k)%2 else 0] for i,l in enumerate(rows) for w in l)
        yield f'word.prevDiff{k}', ''.join(''.join(x for x in w if x not in u) for w,u in zip(words,(['']+words[:-1]) if k==0 else (words[1:]+[''])))
        yield f'word.edgeOrder{k}', ''.join(w[-1 if k else 0]+w[0 if k else -1] for w in words)
        yield f'line.walk{k}', ''.join(w[(j-k)%len(w)] for j,l in enumerate(rows) for w in l)
        yield f'line.wordwalk{k}', ''.join(w[(j-k)%len(w)] for l in rows for j,w in enumerate(l))
    for i in range(2,18):
        for j in range(i):
            yield f'step.{i}.{j}', total[j::i]
            if i<=8:
                yield f'reset.{i}.{j}', ''.join(''.join(l)[j::i] for l in rows)
                yield f'inner.{i}.{j}', ''.join(w[j::i] for w in words)
                yield f'words.{i}.{j}', ''.join(words[j::i])
                for e in [0,-1]:yield f'edge.{i}.{j}.{e}', ''.join(w[e] for w in words[j::i])
                if i<5:
                    yield f'omit.{i}.{j}',''.join(x for n,x in enumerate(total) if n%i!=j)
        yield f'transpose.{i}', ''.join(total[j::i] for j in range(i))
    for s in sorted(set(total)-{'|'}):
        for direction in (-1,1):
            yield f'side.{s}.{direction}', ''.join(total[i+direction] for i,x in enumerate(total) if x==s and 0<=i+direction<len(total))
        yield f'word.exclude.{s}', ''.join(w for w in words if s not in w)
        yield f'word.include.{s}', ''.join(w for w in words if s in w)
    for i in range(2,8):
        yield f'word.lens{i}', ''.join(w for w in words if len(w)==i)
        yield f'word.notlens{i}', ''.join(w for w in words if len(w)!=i)
    for g,items in [('left',[w[0] for w in words]),('right',[w[-1] for w in words]),('mid',[w[len(w)//2] for w in words])]:
        for n in range(2,6):
            yield f'word.arrange.{g}.{n}',''.join(''.join(items[j::n]) for j in range(n))

def allrules(lines,wide=False):
    for name,rows in [('eva',lines),('joined',[[compact(w) for w in l] for l in lines])]:
        t=''.join(chain.from_iterable(rows))
        if not wide:
            yield name+'.direct',t
            for key,seq in chain(wordpaths(rows),grid(rows)):
                yield name+'.'+key,seq
            abc=sorted(set(t)-{'|'})
            for k in range(1,4):
                for null in combinations(abc,k):
                    s=''.join(null)
                    yield name+'.null.'+s,t.translate(str.maketrans('','',s))
        for key,seq in vertical(rows):
            yield name+'.'+key,seq

def paths(lines,wide=False):
    seen=set()
    for name,t in allrules(lines,wide):
        for direction,s in [('+',t),('-',t[::-1])]:
            if len(s)<35 or s in seen:continue
            if '|' in s and max(map(len,s.split('|')))<35:continue
            seen.add(s)
            yield name+direction,s

def real(v,shuffle=False):
    rng=random.Random(621204)
    qs=defaultdict(list);pages=defaultdict(list)
    for r in old.iv.read(v):
        if not r.kind.startswith('P'):continue
        row=[s or '|' for s in r.words]
        if shuffle:rng.shuffle(row)
        if row:pages[r.p].append(row);qs[r.q].append(row)
    for p,l in pages.items():yield p,l,False
    for q,l in qs.items():yield 'quire_'+q,l,True
    yield 'all',list(chain.from_iterable(pages.values())),True
