"""Exact joins between full line readings for a one-group-to-one-letter model."""
from collections import Counter, defaultdict
from bisect import bisect_right
from itertools import chain
from hashlib import sha256
import csv, json
import numpy as np
from reading import bank, parts, WORDS, BASE, read, MODES, table

TARGETS='f84r.15 f84r.22 f75v.47 f75r.38 f81v.18 f108r.48 f108v.52 f108v.40'.split()


def prepared(clean=True):
    yield from bank(clean)


class Letters:
    def __init__(self,blocks,direction):
        self.offset=[]; self.book=[]; page=[]
        i=0
        for g,b,p,x in blocks:
            self.offset.append(i)
            self.book.append((g,b,p,len(x)))
            i+=len(x)+1
            page.append(x[::direction]+'#')
        self.text=''.join(page)
        self.n=len(self.text)
        self.direction=direction
        self.arr=np.frombuffer(self.text.encode('utf-32le'),dtype='<u4')
        self.sep=np.cumsum(np.r_[0,(self.arr==ord('#')).astype(np.int32)],dtype=np.int32)

    def where(self,i,n):
        j=bisect_right(self.offset,i)-1
        g,b,p,size=self.book[j]
        ix=i-self.offset[j]
        pos=ix if self.direction==1 else size-ix-n
        return g,b,p,pos+1

    def positions(self,words):
        n=len(words)
        valid=self.sep[n:]==self.sep[:-n]
        first={}
        for i,k in enumerate(words):
            if k and first.setdefault(k,i)!=i:
                valid &= self.arr[i:i+self.n-n+1]==self.arr[first[k]:first[k]+self.n-n+1]
        return np.flatnonzero(valid).tolist()


def join(lines,text):
    left,right=lines[:2]
    common=sorted(set(left)&set(right))
    ix=[[line.index(w) for w in common] for line in (left,right)]
    src=text.text
    by=defaultdict(list)
    for i in text.positions(left):
        by[''.join(src[i+a] for a in ix[0])].append(i)
    for j in text.positions(right):
        key=''.join(src[j+a] for a in ix[1])
        for i in by.get(key,()):
            mapping=dict(zip(left,src[i:i+len(left)]))
            mapping.update(zip(right,src[j:j+len(right)]))
            yield i,j,mapping


def compact(mapping,keep):
    return tuple((w,mapping[w]) for w in sorted(set(mapping)&keep))


def advance(states,lines,text,scoped):
    # A state only needs the substitutions used again after the new line.
    current=lines[0]
    retain=set(WORDS).union(*lines[1:])
    if not states:return {}
    present=set(dict(next(iter(states))[1]))
    shared=sorted(set(current)&present)
    assert shared
    indexes=[current.index(w) for w in shared]
    upd=sorted((w,current.index(w)) for w in retain.intersection(current)-present)
    lookup=defaultdict(set)
    out={}
    for (group,key),proof in states.items():
        d=dict(key)
        lookup[group,tuple(d[w] for w in shared)].add((compact(d,retain),proof))
    src=text.text
    for i in text.positions(current):
        t=tuple(src[i+a] for a in indexes)
        g=text.where(i,len(current))[0] if scoped else '*'
        if (g,t) not in lookup:continue
        for key,proof in sorted(lookup[g,t]):
            new=tuple(sorted(key+tuple((w,src[i+a]) for w,a in upd)))
            out.setdefault((g,new),proof+(i,))
    return out


def allowed(text,keys,contexts):
    # Search for a fixed set of small words only. No matches can cross '#'.
    by_length=defaultdict(set)
    for key in keys:
        d=dict(zip('ABCDE',key))
        for c in contexts:
            v=''.join(d[w] for w in c)
            by_length[len(v)].add(v)
    seen=set()
    for n,values in by_length.items():
        if len(values)<125:
            seen.update(t for t in values if t in text)
        else:
            for i in range(len(text)-n+1):
                v=text[i:i+n]
                if v in values:seen.add(v)
    ok=set()
    for key in keys:
        d=dict(zip('ABCDE',key))
        if all(''.join(d[w] for w in c) in seen for c in contexts):ok.add(key)
    return ok


def fullkey(mapping):
    return ''.join(mapping[w] for w in WORDS)


def search(lines,text):
    left,right=lines[:2]
    retain=set(WORDS).union(*lines[2:])
    states=[{},{}]
    close=0
    pairs=[]
    for i,j,m in join(lines,text):
        for scoped,one in enumerate(states):
            group=text.where(i,len(left))[0] if scoped else '*'
            if scoped and group!=text.where(j,len(right))[0]: continue
            one.setdefault((group,compact(m,retain)),(i,j))
        if len(left)<=j-i<=1000 and text.sep[i]==text.sep[j]:
            close+=1
        pairs.append((i,j,fullkey(m)))
    return states,close,pairs


def verify(lines,text,proof):
    d={}
    for i,row in zip(proof,lines):
        s=text.text[i:i+len(row)]
        assert '#' not in s and len(s)==len(row)
        for word,c in zip(row,s):
            assert d.setdefault(word,c)==c
    return fullkey(d)


def positive(lines):
    for sign in (1,-1):
        names=list(dict.fromkeys(chain.from_iterable(lines)))
        d={w:chr(97+i%19) for i,w in enumerate(WORDS+[w for w in names if w not in WORDS])}
        fragments=[''.join(d[w] for w in l) for l in lines]
        x=Letters([('synthetic','test',1,''.join(fragments)[::sign])],sign)
        states,close,ps=search(lines,x)
        assert close and ps
        for i in range(2,len(lines)):
            states[1]=advance(states[1],lines[i:],x,True)
        assert fullkey(d) in [verify(lines,x,proof) for proof in states[1].values()]


def execute():
    results=[];data=[];pairsout=[];sample=[];details=[];audit=[]
    pages={m:read(m) for m in MODES}
    context={r['code'] for r in csv.DictReader((BASE/'contexts.tsv').open(),delimiter='\t')}
    for book in pages.values():positive([book[id][1] for id in TARGETS])
    for clean in (True,False):
        blocks=list(parts(prepared(clean),'letter'))
        for direction in (1,-1):
            t=Letters(blocks,direction)
            all_keys=set()
            for mode,book in pages.items():
                lines=[book[id][1] for id in TARGETS]
                assert all(all(row) for row in lines)
                states,close,pairs=search(lines,t)
                for i,j,k in pairs:
                    all_keys.add(k)
                    pairsout.append((int(clean),direction,mode,k,*t.where(i,len(lines[0])),*t.where(j,len(lines[1]))))
                a,b=(int(clean),direction)
                span=[w for n in range(15,23) for w in book[f'f84r.{n}'][1]]
                actual=t.positions(span)
                print('joined',clean,direction,mode,len(pairs),len(set(k for i,j,k in pairs)),close,len(actual),flush=True)
                audit.append([a,b,mode,len(pairs),close,len(span),len(actual)])
                for scoped,st in enumerate(states):
                    for step in range(1,len(lines)):
                        if step>=2:st=advance(st,lines[step:],t,scoped)
                        keys=set()
                        for (g,key),proof in st.items():
                            code=verify(lines,t,proof)
                            keys.add(code)
                            if code in all_keys:
                                details.append((a,b,mode,scoped,step+1,code,g,proof))
                        data.append((a,b,mode,scoped,step+1,keys))
            ok=allowed(t.text,all_keys,context)
            print('admissible',len(ok),'of',len(all_keys),flush=True)
            for a,b,mode,scoped,n,keys in data:
                if (a,b)!=(int(clean),direction):continue
                results.append((a,b,mode,scoped,n,TARGETS[n-1],len(keys),sum(len(set(k))==5 for k in keys),
                                len(keys&ok),sum(len(set(k))==5 for k in keys&ok)))
            done=set()
            for a,b,mode,scoped,n,k,g,proof in details:
                if (a,b)!=(int(clean),direction) or (mode,scoped,n,k) in done: continue
                done.add((mode,scoped,n,k))
                for label,start in zip(TARGETS,proof):
                    cnt=len(pages[mode][label][1])
                    sample.append((a,b,mode,scoped,n,k,int(k in ok),label,*t.where(start,cnt),t.text[start:start+cnt]))
            del t
    table('joined.tsv','hebrew_clean direction mode one_collection lines last keys distinct5 all_contexts all_contexts_distinct5',results)
    table('joined_details.tsv','hebrew_clean direction mode one_collection lines key all_contexts line collection source run_word_start char_start symbol_string',sample)
    table('joined_pairs.tsv','hebrew_clean direction mode key group15 source15 block15 start15 group22 source22 block22 start22',pairsout)
    table('joined_audit.tsv','hebrew_clean direction mode alignment_pairs nearby total_slots continuous',audit)


if __name__=='__main__':execute()
