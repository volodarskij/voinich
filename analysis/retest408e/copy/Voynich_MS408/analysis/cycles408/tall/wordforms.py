from sample import *
from core import DIGRAPHS
import json
codes=('shape','ordinary','davis','other','delete')
rules=(('t','k'),('k','t'),('ke','te'),('te','ke'),('',''))
def expand(s):return ''.join({v:k for k,v in DIGRAPHS.items()}.get(c,c) for c in s)
def surfaces(word):
    u=units(word,True)
    if '?' in word or not re.search('[pf]',u):return []
    return [expand(u.replace('p',p).replace('f',f)) for p,f in rules]
def slot(l,i):
    return l.where(i) if l.kind in ('P0','P1') else l.kind[:1]+'_'+('first' if not i else 'inner')
def sealed(words,held,k):
    src=Counter(held[k])
    return words-src
def run():
    tally=defaultdict(Counter)
    refs=[];tests=[];target0={};plus=set()
    reader={x[0]:[w[0] for w in x[5]] for x in json.loads((B/'concordance.json').read_text())['rows']}
    for ed in FILES:
        for split in (True,False):
            lines=corpus(ed,split)
            registry=defaultdict(list)
            globalbank=Counter();leaveout=defaultdict(Counter)
            for l in lines:
                for j,w in enumerate(l.words):
                    if not w or '?' in w:continue
                    registry[w].append((l,j))
                    if slot(l,j)=='body_inner':
                        globalbank[w]+=1;leaveout[l.quire][w]+=1
            byq={q:sealed(globalbank,leaveout,q) for q in set(v.quire for v in lines)}
            for l in lines:
                for j,w in enumerate(l.words):
                    if not w or '?' in w:continue
                    cat=slot(l,j)
                    candidates=surfaces(w)
                    if candidates:
                        flags=[]
                        if split and ed=='ZL':
                            actual=reader[l.id]
                            ix=j+1 if j<len(actual) and actual[j]==w else actual.index(w)+1 if actual.count(w)==1 else 0
                            assert ix
                            target0[l.id,j+1]=(l.id,j+1,ix,cat,w,*candidates)
                            plus.update(candidates)
                        for rule,s in zip(codes,candidates):
                            hits=registry.get(s,[])
                            pg=sum(ln.page==l.page for ln,_ in hits)
                            same=sum(ln.kind==l.kind for ln,_ in hits)
                            diff=len(hits)-same
                            el=byq[l.quire][s]
                            flags.append(int(bool(hits)))
                            refs.append([ed,int(split),l.id,j+1,cat,w,rule,s,len(hits),pg,same,diff,el])
                        c=tally[ed,int(split),cat,'pf','everywhere']
                        c['n']+=1;c[str(sum(flags[:4]))]+=1
                        c['delete']+=flags[4]
                        for name,a in zip(codes[:4],flags):c[name]+=a
                    if cat not in ('top_inner','body_inner'):continue
                    u=units(w,True)
                    if len(re.findall('[ktpf]',u))!=1:continue
                    m=re.search(r'(ke|te|[ktpf])(?=[CSaoy])',u)
                    if not m:continue
                    t=m[0]
                    if t in ['p','f']:
                        options=candidates;gold=''
                    else:
                        a,b=u[:m.start()],u[m.end():];tag='p' if t in ('t','ke') else 'f'
                        options=surfaces(expand(a+tag+b));gold='davis'
                        # For one-letter examples t->p and k->f preserve the number of loops.
                        if len(t)==1:gold='shape'
                        assert options[codes.index(gold)]==w,(u,t,options,gold)
                    counts=[byq[l.quire][v] for v in options]
                    seen=[n for n,i in enumerate(counts[:4]) if i]
                    lone=codes[seen[0]] if len(seen)==1 else ''
                    c=tally[ed,int(split),cat,'pf' if not gold else 'kt' if len(t)==1 else 'kete','other_quire']
                    c['n']+=1;c[str(len(seen))]+=1
                    for typ,num in zip(codes,counts):c[typ]+=int(num>0)
                    if gold:
                        c['one_right']+=int(lone==gold)
                        c['one_bad']+=int(bool(lone) and lone!=gold)
                    tests.append([ed,int(split),l.id,j+1,cat,w,t,gold,len(seen),lone,*counts])
    material=[]
    for ed in FILES:
        for l in corpus(ed):
            for j,w in enumerate(l.words):
                if w not in plus:continue
                idx=0
                if ed=='ZL':
                    r=reader.get(l.id,[])
                    if j<len(r) and r[j]==w:idx=j+1
                    elif r.count(w)==1:idx=r.index(w)+1
                material.append([w,ed,l.id,j+1,idx,l.kind])
    header='edition split locus position category source'
    tbl('word_rules',header+' rule output total same_panel same_kind different_kind transfer',refs)
    tbl('word_sealed',header+' high expected choices sole '+' '.join(codes),tests)
    stats=[]
    fields=['n',*list('01234'),*codes,'one_right','one_bad']
    for meta,val in sorted(tally.items()):stats.append([*meta,*[val[x] for x in fields]])
    tbl('word_counts','edition split category type bank '+' '.join(fields),stats)
    tbl('choices','locus position map_position category EVA '+' '.join(codes),target0.values())
    tbl('occs','EVA edition locus position map_position kind',material)
    print(len(target0),len(set(r[4] for r in target0.values())),len(plus),len(material))
    for r in stats:
        if r[1] and r[2]=='top_inner':print(*r)
if __name__=='__main__':run()
