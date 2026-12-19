from corpus import *
from itertools import combinations
def datasets():
    d=data('ZL')
    kind={a:t for a,(t,raw,s) in d.items() if pg(a) in SIG and t in ('Cc','Lz')}
    seen={a:z for a,z in kind.items()}
    tab=defaultdict(list)
    for r in core.read('aligned_words.tsv'):
        a=r['locus']
        if a not in seen:continue
        tab['agreed'].append((a,r['ZL_group']+'-'+r['IT_group'],kind[a],r['EVA']))
    for ed in core.FILES:
        for a,(t,_,s) in data(ed).items():
            if a in seen:
                assert t==kind[a]
                for i,w in enumerate(re.split('[.,]',s),1):
                    if w and '?' not in w:tab[ed].append((a,str(i),t,w))
    for r in core.read('historical.tsv'):
        a=r['locus'];ed=r['source']
        if a not in seen or ed not in ('GC','H','RF'):continue
        for i,w in enumerate(re.split('[ .,]',r['text']),1):
            if w and re.fullmatch('[a-z]+' if ed!='GC' else '[a-zA-Z0-9]+',w):
                tab[ed].append((a,str(i),kind[a],w))
    return tab
def analyze():
    images={r['page']:r['image'] for r in core.read('pages.tsv')}
    out=[];counts=[];choices=[];test=[];records=[]
    for ed,obs in datasets().items():
        vault=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
        for a,j,k,w in obs:
            p=pg(a)
            vault[k][w][p].append(a+'#'+j);vault['any'][w][p].append(a+'#'+j)
            records.append((ed,p,a,j,k,w))
        one=[]
        for i,(p,q) in enumerate(combinations(SIG,2)):
            test0=[ed,p,q,int(SIG[p]==SIG[q]),int(images[p]==images[q]),int(list(SIG).index(q)-list(SIG).index(p)),int(i)]
            vals=[]
            for kind in ('Lz','Cc'):
                v=vault[kind]
                cand=sorted(w for w,x in v.items() if p in x and q in x)
                pair=[w for w in cand if len(v[w])==2]
                exclusive=[w for w in pair if len(vault['any'][w])==2]
                vals.extend([len(cand),len(pair),len(exclusive)])
                for w in cand:
                    u=v[w]
                    out.append((*test0[:3],kind,w,' '.join(u[p]),' '.join(u[q]),len(u),len(vault['any'][w]),' '.join(vault['any'][w])))
            counts.append((*test0,*vals));one.append((p,q,vals))
        for kind,index in zip(('shared','rare','exclusive'),(0,1,2)):
            good=[(p,q,v[index],v[index+3]) for p,q,v in one if v[index] and v[index+3]]
            choices.append((ed,kind,len(good),sum(images[p]==images[q] for p,q,x,y in good),sum(SIG[p]==SIG[q] for p,q,x,y in good),' '.join(f'{p}/{q}' for p,q,x,y in good)))
            # Choose two disjoint pairs, with no change in pair structure.
            matches={tuple([p,q]):1 for p,q,x,y in good}
            pairs=list(combinations(SIG,2))
            groups0=[(a,b) for a,b in combinations(pairs,2) if not set(a)&set(b)]
            assert len(groups0)==1485
            sample=Counter(matches.get(a,0)+matches.get(b,0) for a,b in groups0)
            within=Counter(matches.get(a,0)+matches.get(b,0) for a,b in groups0 if all(abs(list(SIG).index(p)-list(SIG).index(q))==1 for p,q in (a,b)))
            test.append((ed,kind,sample[0],sample[1],sample[2],within[0],within[1],within[2]))
    table('overlap.tsv','ed first second register token addr1 addr2 panels panels_both list',out)
    table('overlap_pairs.tsv','ed first second repeat image delta index L C_L E_L R C_R E_R',counts)
    table('overlap_summary.tsv','ed kind simultaneous same_image repeated pairs',choices)
    table('overlap_pairings.tsv','ed kind zero one two adj0 adj1 adj2',test)
    table('overlap_words.tsv','ed panel address position register token',records)
if __name__=='__main__':analyze()
