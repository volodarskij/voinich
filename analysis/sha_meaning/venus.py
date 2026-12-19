"""Audit the Veneris stella fit. Boundaries, transfer and first falsifying symbol."""
from extend import (prepared, parts, read, MODES, TARGETS, WORDS, table,
                    Letters, join, fullkey, bisect_right, defaultdict, Counter)

PHRASE='uenerisstella'
def decoded(mapping,words):return ''.join(mapping.get(w,'·') for w in words)
def hits(text,needle):
    p=text.find(needle)
    while p>=0:
        yield p
        p=text.find(needle,p+1)


def fail_after(mapping,text,continuation):
    """Positions relative to start of the next line, one-based. No text across #."""
    m=mapping.copy()
    for pos,(label,place,w) in enumerate(continuation,1):
        if pos>len(text) or text[pos-1]=='#':
            return pos,label,place,w,m.get(w,'·'),'#'
        got=text[pos-1]
        if w and m.setdefault(w,got)!=got:
            return pos,label,place,w,m[w],got
    return 0,'',0,'','',''


def analyze():
    records=list(prepared())
    blocks=list(parts(records,'letter'))
    books={(g,b):tokens for g,b,tokens in records}
    bounds=[];complete=[];many=[];guard=[]
    corpus=read('ZL')
    words=[corpus[k][1] for k in TARGETS]
    needle=dict(zip(words[1],PHRASE))
    assert len(needle)==12 and decoded(needle,words[1])==PHRASE
    key=''.join(needle[w] for w in WORDS)
    assert key=='erist'
    for mode in MODES:
        reading=read(mode)
        for i in range(13,27):
            row=reading['f84r.'+str(i)][1]
            guard.append([mode,f'f84r.{i}',len(row),sum(w in needle for w in row),decoded(needle,row),' '.join(w or '?' for w in row)])
    table('page_key.tsv','mode locus slots known assigned words',guard)
    for cat,b,first,s in blocks:
        wl=books[cat,b]
        before=0
        cut={0:first-1}
        for pos in range(first-1,len(wl)):
            if wl[pos]=='#':break
            before+=len(wl[pos])
            cut[before]=pos+1
        assert before==len(s)
        bounds.append(cut)
        for i in hits(s,PHRASE):
            assert decoded(needle,corpus['f84r.23'][1])[0]=='a'
            many.append([cat,b,first,i+1,int(i in cut and i+13 in cut),s[i+13:i+14],'a',s[i+13:i+14]=='a'])
    table('venus.tsv','collection source word_start letter_start whole_words next_source next_prediction agrees',many)
    print('Veneris',many)
    texts=Letters(blocks,1)
    seq=words[1];width=len(seq)
    def boundaries(i,n):
        b=bisect_right(texts.offset,i)-1
        x=i-texts.offset[b]
        return x in bounds[b] and x+n in bounds[b]
    joint={(i,j):(k,fullkey(k)) for i,j,k in join(words,texts)}
    selected=set(j for i,j in joint)
    whole_left={j for i,j in joint if boundaries(i,len(words[0]))}
    cont=[(f'f84r.{no}',n,w) for no in range(23,27)
          for n,w in enumerate(corpus[f'f84r.{no}'][1],1)]
    attr=defaultdict(set)
    # Full lines as phrases with existing word boundaries. Forward only.
    limit=defaultdict(Counter)
    examples=[]
    for i in texts.positions(seq):
        a,b,p,j=texts.where(i,width)
        src=texts.text[i:i+width]
        suffix=texts.text[i+width:i+width+1]
        cut=bounds[bisect_right(texts.offset,i)-1]
        for pat in ('all','five'):
            k=src[3:7]+src[8]
            if pat=='five' and len(set(k))<5:continue
            for cat in [a,'ALL']:
                st=limit[cat,pat]
                st['whole_line']+=1
                st['adjacent_dar']+=int(suffix==src[-1])
                st['also15']+=int(i in selected)
                if j-1 in cut and j-1+width in cut:
                    st['boundaries']+=1
                    attr[cat,pat].add(src)
                    st['boundaries_adjacent_dar']+=int(suffix==src[-1])
                    st['boundaries_also15']+=int(i in selected)
                    st['both_bounded']+=int(i in whole_left)
                    if i in selected and cat!='ALL' and pat=='all':
                        phrase=' '.join(books[a,b][cut[j-1]:cut[j-1+width]])
                        fail=fail_after(dict(zip(seq,src)),texts.text[i+width:i+width+len(cont)],cont)
                        examples.append([a,b,p,j,k,phrase,suffix,int(suffix==src[-1]),
                                         len(set(k)),int(i in whole_left),*fail])
    for key in limit:
        limit[key]['distinct_boundary_text']=len(attr[key])
    columns='whole_line adjacent_dar also15 boundaries boundaries_adjacent_dar boundaries_also15 both_bounded distinct_boundary_text'.split()
    table('boundaries.tsv','collection mode '+' '.join(columns),
          ((a,b,*[cnt[k] for k in columns]) for (a,b),cnt in sorted(limit.items())))
    table('bound_candidates.tsv','collection source run_start char key phrase next dar_pass distinct5 whole15 fail_distance line pos token prediction found',examples)
    print('all and five',limit['ALL','all'],limit['ALL','five'])
    for (i,j),(mapping,k) in joint.items():
        g,b,p,off=texts.where(i,len(words[0]))
        if texts.text[j:j+width]==PHRASE:
            label=texts.text[i:i+len(words[0])]
            cut=bounds[bisect_right(texts.offset,i)-1]
            complete.append([g,b,p,off,label,int(off-1 in cut),int(off-1+len(words[0]) in cut)])
    table('venus15.tsv','collection source run_start char segment starts_word ends_word',complete)
    print('Veneris matched to line 15',complete)
    # All matching sources for the following fixed positions of the other line,
    # including internal equality constraints.
    req=[]
    for name in TARGETS:
        line=corpus[name][1]
        pred=decoded(needle,line)
        mask=[(i,c) for i,c in enumerate(pred) if c!='·']
        n=len(line)
        ids=[i for i in texts.positions(line) if all(texts.text[i+d]==c for d,c in mask)]
        req.append([name,pred,len(mask),len(ids),len(set(texts.text[i:i+n] for i in ids))])
    table('venus_requirements.tsv','line partial fixed matching_occurrences distinct',req)
    print(req)
    # Full manuscripts with the 12 fixed values. Unknown positions remain wildcards;
    # every other distinct written form can be assigned afresh.
    for mode in MODES:
        r=read(mode)
        for label in ('f84r.22','f84r.23'):print(mode,label,decoded(needle,r[label][1]))
    assert [r[5] for r in many]==['e','n']


if __name__=='__main__':analyze()
