"""Проверки по PLAN.md. Запуск python3 -B check.py из любого каталога."""
from pathlib import Path
import sys
import csv
import hashlib
import math
from dataclasses import dataclass
from collections import Counter
from os.path import commonprefix
D = Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import iv

A,B = 'f104r.28','f114v.21'
KEYS = {A:'arorsheey', B:'otcheodaiin'}
cases = [('ZL',False),('ZL', True),('IT', False)]
result = {}
def push(name,**row):
    result.setdefault(name,[]).append(dict(version=version,**row))
def save():
    for name,rows in result.items():
        with (D/(name+'.tsv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f, fieldnames=rows[0],delimiter='\t',lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

def lev(a,b):
    v=list(range(len(b)+1))
    for k,c in enumerate(a,1):
        nv=[k]
        for j,d in enumerate(b):
            nv.append(min(nv[j]+1,v[j+1]+1,v[j]+(c!=d)))
        v=nv
    return v[-1]

def pattern(seq):
    table={}
    return ''.join(table.setdefault(a,chr(65+len(table))) for a in seq)
def text(ws):
    return ''.join(x or '?' for x in ws)

@dataclass(frozen=True)
class Site:
    p:int
    line:int
    a:int
    b:int
    name:str
    form:str
    def before(self):
        return words[self.p][:self.a]
    def after(self):
        return words[self.p][self.b:]
    def pos(self):
        return len(pages[self.p]),self.line
    def slot(self):
        return (self.a+self.b)/(2*len(words[self.p]))
    def tag(self):
        return self.name+'@'+str(self.a+1)
    def internal(self):
        return self.line not in [1,len(pages[self.p])]

def runs():
    for i,rs in enumerate(pages):
        k=0
        for line,r in enumerate(rs,1):
            for j in range(len(r.words)):
                for n in (1,2):
                    w=r.words[j:j+n]
                    if len(w)==n and all(w):
                        yield Site(i,line,k+j,k+j+n,r.name,text(w))
            k+=len(r.words)

def positions():
    for key,s in targets.items():
        ws=words[s.p]
        t=pages[s.p][s.line-1]
        left=s.a-sum(len(r.words) for r in pages[s.p][:s.line-1])
        push('target',id=key,para=names[s.p],nlines=s.pos()[0],line=s.line,line_before=left,
            line_after=len(t.words)-left-(s.b-s.a),before=s.a,after=len(ws)-s.b,
            eva_before=len(text(s.before())),eva_after=len(text(s.after())),midpoint=round(s.slot(),5),
            left=' '.join(s.before()),right=' '.join(s.after()))
    delta=abs(targets[A].slot()-targets[B].slot())
    for key,other in [(A,B),(B,A)]:
        src,tgt=targets[key],targets[other]
        for length in [(len(tgt.form),len(tgt.form)),(9,11)]:
            for share in [False, True]:
                u=[x for x in sites if x.p!=src.p and length[0]<=len(x.form)<=length[1]
                   and x.b-x.a==tgt.b-tgt.a and (not share or x.name.split('.')[0]==other.split('.')[0])]
                assert tgt in u
                opts={'all':u,'3line':[x for x in u if x.pos()[0]==3],'interior':[x for x in u if x.internal()],
                      '3int':[x for x in u if x.pos()[0]==3 and x.internal()]}
                for keyfilter,candidates in opts.items():
                    same=[x for x in candidates if x.pos()==src.pos()]
                    close=[x for x in same if abs(x.slot()-src.slot())<=delta+1e-10]
                    push('placement',source=key,span=length[0] if length[0]==length[1] else '9-11',
                        scope='page' if share else 'quire',restrict=keyfilter,total=len(candidates),
                        same=len(same),close=len(close),target_distance=round(delta,5),
                        examples=' '.join(x.tag() for x in close[:12]))
    for scope in ('page','quire'):
        pools=[]
        for key in [A,B]:
            t=targets[key]
            pool=[x for x in sites if x.b-x.a==t.b-t.a and len(x.form)==len(t.form)
                  and (scope=='quire' or x.name.split('.')[0]==key.split('.')[0])]
            pools.append(pool)
        for restricted in (False,True):
            x,y=([a for a in z if not restricted or a.internal()] for z in pools)
            pairs=[(a,b) for a in x for b in y if a.name.split('.')[0]!=b.name.split('.')[0]]
            matched=[(a,b) for a,b in pairs if a.pos()==b.pos()]
            matches=[(a,b) for a,b in matched if abs(a.slot()-b.slot())<=delta+1e-10]
            push('pairs',scope=scope,interior=restricted,n1=len(x),n2=len(y),pairs=len(pairs),
                matched=len(matched),close=len(matches),examples=' '.join(a.tag()+'~'+b.tag() for a,b in matches[:6]))

def tails(rows,book):
    lab=next(r for r in rows if r.name=='f66r.82')
    tail=text(lab.words).split('daiin' if book=='ZL' else 'otcheo')[1]
    t=targets[B]
    ctrl=[x for x in sites if x.b-x.a==1 and x.form.endswith('daiin')]
    def follow(x):
        return text(x.after()).split('?')[0]
    def seek(x):
        # Свободное смещение в любом направлении, никогда через зачёркнутое место или лакуну.
        strings=(text(x.before())+'?'+text(x.after())).split('?')
        options=[(lev(tail,z[j:j+len(tail)]),z[j:j+len(tail)]) for z in strings
                    for j in range(len(z)-len(tail)+1)]
        return min(options,default=(None,None))
    d={}
    for x in ctrl:
        w=follow(x)[:len(tail)]
        shift,z=seek(x)
        dist=lev(w,tail) if len(w)==len(tail) else None
        push('continuations',where=x.tag(),head=x.form,tail=tail,following=w,
            prefix=len(commonprefix([w,tail])),distance=dist,best_in_para=z,free_distance=shift)
        d[x]=(dist,shift)
    for k,label in [(0,'next'),(1,'anywhere')]:
        for low in (5,9):
            c=[x for x in ctrl if len(x.form)>=low]
            subset=[(d[x][k],x.tag()) for x in c if d[x][k] is not None]
            threshold=d[t][k]
            push('tail_results',mode=label,min_length=low,total=len(c),scorable=len(subset),target=threshold,
                better=sum(a<threshold for a,_ in subset),tied=sum(a==threshold for a,_ in subset),
                best=sorted(subset)[:4])
    for key,s in targets.items():
        for mark in ([tail] if key==B else ['valschvbrensonimgafmicho','valschvbrensonimgeismilch']):
            stream=text(s.after())
            exact=[j for j in range(len(stream)-len(mark)+1) if pattern(mark)==pattern(stream[j:j+len(mark)])]
            push('patterns',where=key,mark=mark,source=stream[:len(mark)],mark_pattern=pattern(mark),
                source_pattern=pattern(stream[:len(mark)]),matches=exact,
                all_words=' '.join(s.after()),contains_chty='chty' in stream)

def features(ws,mode):
    if mode=='words':
        return Counter(w for w in ws if w)
    return Counter(w[j:j+3] for w in ws for j in range(len(w)-2))

def cosine(a,b,idf):
    def norm(a):
        return math.sqrt(sum((f*idf[k])**2 for k,f in a.items()))
    return sum(a[k]*b[k]*idf[k]**2 for k in sorted(a.keys()&b.keys()))/(norm(a)*norm(b) or 1)
def extended(s,pad):
    i=s.p
    lst=s.before()+s.after()
    for neighbor in (i-1,i+1):
        if pad and 0<=neighbor<len(words) and pages[neighbor][0].p==pages[i][0].p:
            lst+=words[neighbor]
    return lst

def contexts():
    a,b=targets[A],targets[B]
    for k,f in [('left',lambda x:x.before()), ('right',lambda x:x.after()),('left2',lambda x:x.before()[-2:]),
                ('right2',lambda x:x.after()[:2]),('all',lambda x:extended(x,0)),('adjacent',lambda x:extended(x,1))]:
        push('overlap',side=k,shared=' '.join(sorted(set(f(a))&set(f(b))-{''})))
    for key,other in [(A,B),(B,A)]:
        src,tgt=targets[key],targets[other]
        # Одинаковая длина пропуска у всех кандидатов. В контролях выбираем по позиции без чтения содержания.
        opts={}
        for x in sites:
            if x.pos()!=(3,2) or x.b-x.a!=tgt.b-tgt.a or pages[x.p][0].p==pages[src.p][0].p:
                continue
            opts.setdefault(x.p,[]).append(x)
        for restrict in ['3line','exact_length']:
            masked={}
            for i,arr in opts.items():
                usable=[x for x in arr if restrict=='3line' or len(x.form)==len(tgt.form)]
                if usable:
                    masked[i]=min(usable,key=lambda x:abs(x.slot()-src.slot()))
            assert tgt.p in masked
            masked[tgt.p]=tgt
            for mode in ('words','trigrams'):
                df=Counter()
                for ws in words:
                    df.update(features(ws,mode).keys())
                idf={k:math.log((len(words)+1)/(v+1))+1 for k,v in df.items()}
                if restrict=='3line':
                    same=[i for i,rs in enumerate(pages) if len(rs)==3 and pages[i][0].p!=pages[src.p][0].p]
                    def sides(i):
                        return features(pages[i][0].words+pages[i][2].words,mode)
                    sim={i:cosine(sides(src.p),sides(i),idf) for i in same}
                    val=sim[tgt.p]
                    for scope in ('page','quire'):
                        z=[i for i in same if scope=='quire' or pages[i][0].p==pages[tgt.p][0].p]
                        push('outer_lines',query=key,feature=mode,scope=scope,
                             rank_lo=1+sum(sim[i]>val+1e-10 for i in z),
                             rank_hi=sum(sim[i]>=val-1e-10 for i in z),total=len(z),best=names[max(z,key=sim.get)])
                for width in [0,1]:
                    query=features(extended(src,width),mode)
                    scores={i:cosine(query,features(extended(x,width),mode),idf) for i,x in masked.items()}
                    for scope in ('quire','page'):
                        cand=[i for i in masked if scope=='quire' or pages[i][0].p==pages[tgt.p][0].p]
                        value=scores[tgt.p]
                        ordered=sorted(cand,key=lambda i:-scores[i])
                        push('compare',query=key,target=other,restriction=restrict,scope=scope,feature=mode,adjacent=width,
                            score=round(value,6),rank_lo=1+sum(scores[i]>value+1e-10 for i in cand),
                            rank_hi=sum(scores[i]>=value-1e-10 for i in cand),total=len(cand),best=names[ordered[0]],
                            best_value=round(scores[ordered[0]],6),
                            top=' '.join(names[i] for i in ordered[:5]))
    for i,ws in enumerate(words):
        if 'olkeechy' in text(ws):
            push('extra',para=names[i],exact='olkeechy' in ws,exact_sheey='sheey' in ws,contains_sheey='sheey' in text(ws),
                 phrase='sheeyolkeechy' in text(ws),context=' '.join(x or '?' for x in ws))

def additional():
    """Дополнительные проверки по PLAN_EXTRA.md. Вызывается из check.py."""
    import re
    from itertools import combinations
    from functools import lru_cache

    def measure(w,mode):
        if mode=='eva':
            return len(w)
        return len(re.findall(r'c[kptf]h|[cs]h|.' if mode=='bench' else r'c[kptf]h|[cs]h|i+n|e+|.', w))
    def dimensions(ws):
        return [len(ws)]+[sum(measure(w,k) for w in ws) for k in ['eva','bench','ligature']]
    @lru_cache(None)
    def outside(x):
        return dimensions(x.before()+x.after())
    for x in targets.values():
        push('lengths',id=x.name,left=dimensions(x.before()),right=dimensions(x.after()),rest=outside(x),
             all_units=dimensions(words[x.p]))
    u,v=targets[A],targets[B]
    def folio(x):
        return pages[x][0].p
    def similar(t):
        return [x for x in sites if '' not in words[x.p] and len(x.form)==len(t.form) and x.b-x.a==t.b-t.a]
    poolA,poolB=similar(u),similar(v)
    for restrict in ['same_pos','middle3']:
        comparisons=[(x,y) for x in poolA for y in poolB if folio(x.p)!=folio(y.p) and x.pos()==y.pos()
                     and (restrict=='same_pos' or x.pos()==(3,2))]
        assert (u,v) in comparisons
        match=[[a==b for a,b in zip(outside(x),outside(y))] for x,y in comparisons]
        push('equality',restriction=restrict,comparisons=len(comparisons),equal_word=sum(a[0] for a in match),
            equal_eva=sum(a[1] for a in match),equal_bench=sum(a[2] for a in match),
            equal_ligature=sum(a[3] for a in match),equal_any=sum(map(any,match)),
            examples=' '.join(x.tag()+'~'+y.tag() for (x,y),a in zip(comparisons,match) if a[1])[:450])
    all3=[i for i,p in enumerate(pages) if len(p)==3 and '' not in words[i] and len(text(p[1].words))>=11]
    lengths={i:len(text(words[i])) for i in all3}
    for scope in ['quire','page']:
        cmp=[(i,j) for i in all3 for j in all3 if folio(i)!=folio(j)
             and (scope=='quire' or (folio(i)==folio(u.p) and folio(j)==folio(v.p)))]
        passed=[(i,j) for i,j in cmp if lengths[i]-9==lengths[j]-11]
        push('paragraph_eva',scope=scope,paragraphs=len(all3) if scope=='quire' else len({k for ij in cmp for k in ij}),
             pairs=len(cmp),equal=len(passed),equal_unmasked=sum(lengths[i]==lengths[j] for i,j in cmp),
             similar_unmasked=sum(abs(lengths[i]-lengths[j])<=2 for i,j in cmp),
             examples=' '.join(names[i]+'~'+names[j] for i,j in passed[:10]))

    freq=Counter(w for ws in words for w in ws if w)
    by_page={}
    for i,ws in enumerate(words):
        by_page.setdefault(folio(i),set()).update(w for w in ws if freq[w]==2)
    raw=[]
    for first,second in combinations(by_page,2):
        common=sorted(by_page[first]&by_page[second])
        push('page_pairs',one=first,two=second,n=len(common),shared=' '.join(common))
        raw.append(len(common))
        if first==folio(u.p) and second==folio(v.p):
            actual=len(common)
    push('shared_rare',pairs=len(raw),atleast_one=sum(a>0 for a in raw),actual=actual,
        atleast_actual=sum(a>=actual for a in raw),max_count=max(raw))
    for t,other in [(u,v),(v,u)]:
        controls=[x for x in similar(t) if x.pos()==(3,2) and x.after() and folio(x.p)!=folio(other.p)]
        for mode in ('right','either'):
            def hints(x):
                return set([x.after()[0]]+([x.before()[-1]] if mode=='either' else [])) & by_page[folio(other.p)]
            push('next_rare',where=t.name,mode=mode,target=' '.join(sorted(hints(t))),valid=len(controls),
                 found=sum(bool(hints(x)) for x in controls),other_page=folio(other.p),
                 examples=' '.join(x.tag() for x in controls if hints(x)))

    # Доля пар с редким соседом на другой странице, контроль направленного отбора.
    for how in ['exact','9-11']:
        def candidate(t):
            return [x for x in sites if x.pos()==(3,2) and x.b-x.a==t.b-t.a and
                (len(x.form)==len(t.form) if how=='exact' else 9<=len(x.form)<=11)]
        for radius in [1,2,99]:
            def surroundings(x):
                return set(x.before()[-radius:]+x.after()[:radius])
            base1,base2=candidate(u),candidate(v)
            crosschecks=[]
            for x in base1:
                for y in base2:
                    if folio(x.p)==folio(y.p):
                        continue
                    rare=by_page[folio(x.p)]&by_page[folio(y.p)]
                    local_x=surroundings(x)
                    local_y=surroundings(y)
                    common_x=rare & local_x - set(words[y.p][y.a:y.b])
                    common_y=rare & local_y - set(words[x.p][x.a:x.b])
                    if how=='exact' and radius==1 and (common_x or common_y):
                        push('rare_matches',first=x.tag(),second=y.tag(),words=' '.join(sorted(common_x|common_y)))
                    crosschecks.append([x.after()[0] in common_x, bool(common_x or common_y),
                                        bool(common_x & common_y),bool(common_x & set(words[y.p])) or bool(common_y & set(words[x.p]))])
            push('rare_sensitivity',how=how,radius=radius,pairs=len(crosschecks),
                 oriented_right=sum(z[0] for z in crosschecks),either_direction=sum(z[1] for z in crosschecks),
                 both_contexts=sum(z[2] for z in crosschecks),other_paragraph=sum(z[3] for z in crosschecks))
    push('olkeechy',lines=' '.join(r.name for r in rows if 'olkeechy' in r.words))
    for phrase in ['valsch vbren so nim geis milch','valsch vbren so nim gaf mich o']:
        ws=phrase.split()
        after=u.after()[:len(ws)]
        push('word_patterns',phrase=phrase,following=' '.join(after),pattern_source=pattern(after),pattern_mark=pattern(ws),
             equal=pattern(after)==pattern(ws))

for book,join in cases:
    version=book+('_join' if join else '_split')
    rows=iv.read(book,join)
    pages=[]
    for r in rows:
        if r.q!='T' or r.ill!='S' or not r.kind.startswith('P'):
            continue
        if r.start:
            pages.append([])
        pages[-1].append(r)
    assert all(para[-1].end and len({r.p for r in para})==1 for para in pages)
    words=[[w for r in rs for w in r.words] for rs in pages]
    names=[rs[0].name+'-'+str(rs[-1].line) for rs in pages]
    sites=list(runs())
    targets={x.name:x for x in sites if KEYS.get(x.name)==x.form}
    assert sorted(targets)==[A,B]
    print(version,len(pages),Counter(len(p) for p in pages),hashlib.sha256(iv.FILES[book].read_bytes()).hexdigest())
    positions()
    tails(rows,book)
    contexts()
    additional()
save()
