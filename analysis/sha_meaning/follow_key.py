"""Follow the first 12 or 13 letters through the whole paragraph.
A repeated token makes one real prediction, an unseen one is free.
"""
from pathlib import Path
import math,csv
from collections import Counter,defaultdict
from itertools import product
from hashlib import sha256
from bisect import bisect_right
import numpy as np
from extend import Letters, parts, prepared, join, WORDS
from loci import raw,corpus,table,BASE,MODES,text_fields

N=9999


def variants():
    for m in MODES:
        yield m,[corpus(m)[f'f84r.{no}'][1] for no in range(22,27)]
    for bits in product([0,1],repeat=5):
        consumed=iter(bits)
        lines=[]
        for i in range(22,27):
            r=raw()[f'f84r.{i}']['ZL']
            text=''.join(c if c!=',' else '' if next(consumed) else '.' for c in r)
            ls,gap=text_fields(text,'ZL')
            assert all(ls)
            lines.append(ls)
        assert next(consumed,None) is None
        name=''.join(map(str,bits))
        if name in ('00000','11111'):
            ed='ZL' if name[0]=='0' else 'ZL+'
            assert lines==[corpus(ed)[f'f84r.{no}'][1] for no in range(22,27)]
        yield name,lines


def sources(bank,lt,lines):
    # A separate walk starting from matching *letter* positions, then checking
    # whole-word boundaries in the source books.
    result={}
    for width in [13,12]:
        header=next(ls[0] for _,ls in lines if len(ls[0])==width)
        idx=lt.positions(header)
        wanted=defaultdict(list)
        for i in idx:
            j=bisect_right(lt.offset,i)-1
            wanted[j].append(i-lt.offset[j])
        allhits=[]
        for n,(cat,k,start,toks) in enumerate(parts(bank,'word')):
            if n not in wanted:continue
            offs={0:start};b=0
            for i,t in enumerate(toks,start):
                b+=len(t);offs[b]=i+1
            s=lt.offset[n]
            for i in wanted[n]:
                if i not in offs or i+width not in offs:continue
                raw_text=lt.text[s+i:s+min(b,i+65)]
                assert '#' not in raw_text
                allhits.append((cat,k,offs[i],s+i,raw_text))
        result[width]=allhits
    rec=Counter((r['collection'],r['source'],int(r['word_start']),r['sha256']) for r in csv.DictReader((BASE/'reader_keys.tsv').open(),delimiter='\t'))
    assert rec==Counter((cat,k,word,sha256(t[:13].encode()).hexdigest()) for cat,k,word,_,t in result[13])
    return result


def march(flat,text):
    mapping={};n=forced=0;bad=['end','',0,'','','']
    for i,(tag,pos,w) in enumerate(flat):
        if i>=len(text):break
        if w and w in mapping:
            if mapping[w]!=text[i]:
                bad=['conflict',tag,pos,w,mapping[w],text[i]]
                break
            forced+=1
        elif w:mapping[w]=text[i]
        n+=1
    else:bad=['success','',0,'','','']
    return n,forced,bad,mapping


def joins(first,prior,text):
    pairs=defaultdict(list)
    for i,j,key in join([prior,first],text):
        pairs[j].append(tuple(key.items()))
    return pairs


def eligible(d,valid):
    return any(all(w not in d or d[w]==v for w,v in terms) for terms in valid)


def shuffled(flat,source,width=13,n=N):
    # Keep every selected beginning in place. Exchange suffixes between the
    # observed candidates within each collection, including their end stops.
    inv={};same=[]
    for j,(_,_,w) in enumerate(flat):
        if w and w in inv:same.append((inv[w],j))
        if w:inv[w]=j
    assert same[0]==(6,7)
    same=same[1:]
    total=np.zeros((n+1,len(same)+1),np.int32)
    rng=np.random.default_rng(2164293)
    for cat in sorted(set(r[0] for r in source)):
        lines=[r[-1] for r in source if r[0]==cat];size=len(lines)
        raw=np.array([[ord(c) for c in s[:len(flat)].ljust(len(flat),'#')] for s in lines],np.int32)
        row=np.arange(len(raw))
        for index in range(n+1):
            order=rng.permutation(size) if index else row
            ids=row
            total[index,0]+=size
            for h,(i,j) in enumerate(same,1):
                q=order[ids]
                target=raw[q,j]
                ref=raw[ids if i<width else q,i]
                ids=ids[(target!=35)&(ref==target)]
                total[index,h]+=len(ids)
                if not len(ids):break
    results=[]
    for h,v in enumerate(total.T):
        mx=np.sum(v[1:]>0)
        ge=np.sum(v[1:]>=v[0])
        value=['f84r.22',8,'qokeedy'] if h==0 else list(flat[same[h-1][1]])
        results.append([h+1,*value,int(v[0]),round(float(v[1:].mean()),6),int(mx),n,round((mx+1)/(n+1),6),
                        int(ge),round((ge+1)/(n+1),6)])
    table('key_permutations.tsv','forced line pos group observed mean any n p_any ge tail',results)
    return total[0]


def main():
    variants_list=list(variants())
    records=list(prepared())
    src=Letters(list(parts(records,'letter')),1)
    avail=sources(records,src,variants_list)
    print('Starts',[(n,len(q)) for n,q in avail.items()],flush=True)
    links={}
    report=[];stop=[];cases=[];special=[];leaders=[]
    for ed,lines in variants_list:
        prior=corpus('IT' if ed=='IT' else 'ZL')[f'f84r.15'][1]
        width=len(lines[0])
        flat=[(f'f84r.{i}',j,w) for i,line in enumerate(lines,22) for j,w in enumerate(line,1)]
        key=width,len(prior)
        if key not in links:links[key]=joins(lines[0],prior,src)
        lookup=links[key]
        hits=[];distribution=Counter()
        for cat,k,word,offset,s in avail[width]:
            n,forced,bad,assign=march(flat,s)
            assert n>=width
            priorok=eligible(assign,lookup.get(offset,[]))
            distinct=len(set(assign[w] for w in WORDS))
            row=[ed,cat,k,word,width,n,forced,distinct,int(bool(lookup.get(offset))),int(priorok),*bad]
            hits.append(row)
            distribution[n,forced,bad[0]]+=1
            if (k,word) in [('b4',13267),('pliny_XVIII',16374)] or s[:13]=='uenerisstella':
                special.append(row)
        for (n,forced,reason),cnt in sorted(distribution.items()):stop.append([ed,n,forced,reason,cnt])
        for kind in ('all','five','allows15','both'):
            chosen=[r for r in hits if (kind not in ('five','both') or r[7]==5) and
                    (kind not in ('allows15','both') or r[9])]
            best=max([r[5] for r in chosen],default=0)
            nbest=max([r[6] for r in chosen],default=0)
            passing=sum(r[10]=='success' for r in chosen)
            top=[r for r in chosen if r[5]==best]
            report.append([ed,kind,width,len(flat),len(chosen),best,nbest,len(top),passing])
            if kind=='all':
                leaders+=top[:10]
                if ed in MODES:print(ed,*report[-1],top[0][1:5],flush=True)
        if ed=='ZL':
            result=shuffled(flat,avail[width])
            assert all(c==sum(r[6]>=h for r in hits) for h,c in enumerate(result,1))
            print('Observed',result[:8],flush=True)
    line='reading collection source word_start header matched forced distinct5 prior_possible prior_still_possible reason line pos group required found'
    table('key_special.tsv',line,special)
    table('key_leaders.tsv',line,leaders)
    table('key_stop.tsv','reading matched forced reason count',stop)
    table('key_variants.tsv','reading set width total_slots starts best best_forced ties success',report)
    assert not any(r[-1] for r in report)


if __name__=='__main__':main()
