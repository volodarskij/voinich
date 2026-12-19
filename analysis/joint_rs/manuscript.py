from joint import *

def templates():
    raw=[x['ZL'] for x in tsv(SOURCE) if x['locus'] in {f'f84r.{i}' for i in range(22,27)}]
    assert sum(x.count(',') for x in raw)==5
    qs={}
    for mode in ('ZL','IT'):
        data=read(mode)
        train=[data['f84r.'+str(k)][1] for k in range(22,27)]
        test=[data['f84r.'+str(k)][1] for k in range(27,31)]
        if mode=='IT':
            qs[mode]=(train+test,len(sum(train,[])))
            continue
        for bits in itertools.product('01',repeat=5):
            gen=iter(bits)
            lines=[words(re.sub(',',lambda _:'.' if next(gen)=='1' else '',s)) for s in raw]
            if bits==tuple('11111'):assert lines==train
            qs['Z'+''.join(bits)]=(lines+test,len(sum(lines,[])))
    return qs

def per_side():
    selected={};counts=[]
    for mode in ('ZL','IT'):
        pages=defaultdict(list)
        for loc,(kind,line) in read(mode).items():
            if kind.startswith('P') and loc.split('.')[0] not in ('f84r','f84v'):
                pages[loc.split('.')[0]].append((loc,line))
        for page,raw in pages.items():
            candidates=[]
            for j,(loc,line) in enumerate(raw):
                lines=[];k=0
                for _,xs in raw[j:]:
                    lines.append(xs);k+=len(xs)
                    if k>=96:break
                if k<96:break
                e=edges(lines,60)
                n=sum(j<60 for i,j,*_ in e);pred=sum(i<60<=j for i,j,*_ in e)
                candidates.append((n,-j,loc,pred,lines))
            if not candidates:continue
            n,j,loc,pred,lines=max(candidates)
            keep=n>=12 and pred>=5
            counts.append((mode,page,loc,n,pred,int(keep)))
            if keep:selected[mode+'_'+loc]=(lines,60)
    table('page_selection.tsv','mode side locus train_checks fixed_test included',counts)
    return selected
def alternates():
    # Order and alternative units frozen independently from any candidate.
    q={}
    for case,(ls,n) in templates().items():
        if case not in ('Z11111','IT','Z00000','Z10000'):continue
        for name,fn in [('initial',lambda w:w[:2]),('final',lambda w:w[-2:]),('edges',lambda w:w[:1]+w[-1:]),
                       ('q',lambda w:w[1:] if w.startswith('qo') else w),
                       ('runs',lambda w:re.sub('i+','i',re.sub('e+','e',w))),
                       ('skeleton',lambda w:w.replace('k','t').replace('sh','ch'))]:
            q[case+'_'+name]=([[fn(w) for w in line] for line in ls],n)
        for name,reverse in [('rl',lambda i:True),('snake',lambda i:i%2),('back_snake',lambda i:1-i%2)]:
            q[case+'_'+name]=([line[::-1] if reverse(i) else line for i,line in enumerate(ls)],n)
        for name,pat in [('eva','.'),('glyph','c[ktfp]h|[cs]h|.')]:
            lines=[[t for w in xs for t in (re.findall(pat,w) if w else [''])] for xs in ls]
            q[case+'_'+name]=(lines,60)
    return q
def shuffled(runs):
    # Same split choice for each randomized corpus. Permute intact blocks
    # of 1 or 2 groups as indivisible strings, preserving optional comma links.
    raw=[x['ZL'] for x in tsv(SOURCE) if x['locus'] in {f'f84r.{i}' for i in range(22,27)}]
    cells=[re.sub('[{}]|<[%$]>','',s).split('.') for s in raw]
    assert all('.'.join(xs).count(',')==s.count(',') for xs,s in zip(cells,raw))
    t=templates()
    ans={}
    for rep in range(1,runs+1):
        rng=random.Random(911674+rep)
        source=[]
        for row,xs in enumerate(cells):
            blocks=[xs[j:j+2] for j in range(0,len(xs),2)]
            if row>=2:rng.shuffle(blocks)
            source.append('.'.join(sum(blocks,[])))
        for key,(lines,n) in t.items():
            if key=='IT':
                clone=[]
                for row,xs in enumerate(lines[:5]):
                    blocks=[xs[j:j+2] for j in range(0,len(xs),2)]
                    if row>=2:rng.shuffle(blocks)
                    clone.append(sum(blocks,[]))
            else:
                g=iter(key[1:]);clone=[words(re.sub(',',lambda _:'.' if next(g)=='1' else '',s)) for s in source]
                # Reordering comma cells can relabel split bits; all 32 still present.
                n=sum(map(len,clone))
            ans['P%02d_'%rep+key]=(clone+lines[5:],n)
    return ans
def library():
    lib=dict(core())
    for k,s in additions():
        assert k not in lib and re.fullmatch('[a-z]+',s)
        lib[k]=s
    return lib
def census(lib):
    c=defaultdict(Counter)
    for k,s in lib.items():
        r=c[category(k)];r['segments']+=1;r['letters']+=len(s)
        for n in [54,59,60,96]:r[n]+=max(0,len(s)-n+1)
    table('bank.tsv','group records letters starts54 starts59 starts60 starts96',((k,*(r[i] for i in ['segments','letters',54,59,60,96])) for k,r in sorted(c.items())))
    table('catalog.tsv','source letters sha256',((k,len(s),hashlib.sha256(s.encode()).hexdigest()) for k,s in lib.items()))
def run(q,lib,name,m=26,near=True):
    assert min(sum(r[1]<n for r in edges(ls,n)) for ls,n in q.values())>=(10 if near else 6)
    search(q,lib,name,m,near)
    audit(q,lib,name,m)
def main():
    q=templates();lib=library();census(lib)
    for m in (26,23,22):run(q,native(lib,m),'main'+str(m),m)
    run(q,dict(controls()),'late')
    run(alternates(),lib,'alt')
    run(per_side(),lib,'pages')
    run(shuffled(19),lib,'null')
if __name__=='__main__':main()
