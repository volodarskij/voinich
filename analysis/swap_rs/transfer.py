"""Look for text around reversals. Necessary conditions are tested before any key."""
from common import *
W=64
M1={'f75r','f75v','f84r','f84v'}
def pages(mode):
    source=read(mode)
    groups=defaultdict(list)
    with SOURCE.open(encoding='utf-8') as fp:
        for record in csv.DictReader(fp,delimiter='\t'):
            name=record['locus']
            if name not in source:continue
            kind,seq=source[name]
            if not kind.startswith('P'):continue
            raw=re.sub(r'<![^>]*>','',record[mode[:2]])
            breaks=set()
            # Recover barriers without renumbering possible missing tokens.
            pieces=re.split('<->|<~>',raw)
            if len(pieces)>1:
                idx=iter(i for i,w in enumerate(seq) if w)
                last=-1
                for piece in pieces:
                    if last!=-1:breaks.add(last)
                    for w in words(piece,mode.endswith('+')):
                        if w:
                            last=next(idx)
                            assert seq[last]==w
                assert next(idx,None) is None
            groups[record['page']].append((name,seq,breaks))
    for page,raw in groups.items():
        labels,lines,br=zip(*raw)
        loc=[k+':'+str(i+1) for k,line in zip(labels,lines) for i in range(len(line))]
        yield page,loc,*tags(lines,br)

def relaxed(seq,roles):
    # A triggered token may have any reading, and also reset the key of that
    # word arbitrarily AFTER the occurrence. Both fixed and lasting shifts
    # are included. Only equalities between untouched occurrences survive.
    last={};links=[]
    for j,(w,r) in enumerate(zip(seq,roles)):
        if not w:continue
        if any(r):
            last.pop(w,None)
        else:
            if w in last:links.append((last[w],j,0))
            last[w]=j
    return links

def run():
    bank=Index({k:''.join(ws) for k,ws in latin().items()})
    cap=bank.valid(W).bit_count()
    print('Bank',len(bank.keys),cap,flush=True)
    write('sources.tsv','book n64 sha256',[(k,sum(max(0,len(s)-W+1) for s in ''.join(ws).split('#')),hashlib.sha256(''.join(ws).encode()).hexdigest()) for k,ws in latin().items()])
    assert sum(int(x['n64']) for x in csv.DictReader((ROOT/'sources.tsv').open(),delimiter='\t'))==cap
    cache={};rows=[];cases=[];hits=[];summary=[]
    def evaluate(n,links):
        key=n,tuple(links)
        if key not in cache:
            mask=bank.query(n,links)
            cache[key]=mask.bit_count(),list(starts(mask)) if mask.bit_count()<100 else None
        return cache[key]
    for mode in ('ZL','IT','ZL+'):
        for page,loc,flat,roles,events in pages(mode):
            if not events:continue
            wanted=defaultdict(list)
            for x,p in events:
                for start in range(max(0,p+2-W),min(x,len(flat)-W)+1):
                    wanted[start].append((x,p))
            evcnt=Counter()
            for s,pairs in sorted(wanted.items()):
                seq=flat[s:s+W];r=roles[s:s+W]
                links=relaxed(seq,r)
                if len(links)<8:continue
                evcnt.update(pairs)
                n,ids=evaluate(W,links)
                assert ids is not None
                # Every retained start meets the relaxed conditions. Test
                # every exact rule on this complete set of candidates.
                counts=[]
                for name,rule in RULES.items():
                    fx=effects(seq,r,rule)
                    checks=constraints(seq,fx)
                    # Relaxed links are necessary under each exact model.
                    assert all(seq[a]==seq[b] and fx[a]==fx[b] for a,b,d in links)
                    found=[i for i in ids if all(shift(bank.s[i+a],d)==bank.s[i+b] for a,b,d in checks)]
                    counts.append(len(found))
                    for i in found:
                        hits.append([mode,loc[s],name,*bank.where(i),bank.s[i:i+W]])
                for i in ids:hits.append([mode,loc[s],'free',*bank.where(i),bank.s[i:i+W]])
                rows.append([mode,page,loc[s],loc[s+W-1],len(pairs),sum(not w for w in seq),len(links),n,*counts])
            for a,b in events:
                cases.append([mode,page,loc[a],loc[b],flat[a],flat[a+1],evcnt[a,b]])
        for scope in ('all','outside_M1','f84r'):
            def keep(row):
                return row[0]==mode and (scope=='all' or (row[1] not in M1 if scope=='outside_M1' else row[1]=='f84r'))
            q=list(filter(keep,rows));ev=list(filter(keep,cases))
            res=[mode,scope,len(ev),sum(a[-1]>0 for a in ev),len({a[1] for a in q}),len(q),sum(a[5]==0 for a in q),
                 cap,*(sum(a[i] for a in q) for i in range(7,8+len(RULES)))]
            summary.append(res);print(*res,flush=True)
    names=' '.join(RULES)
    write('windows.tsv','mode page from to reversals unknown constraints free '+names,rows)
    write('events.tsv','mode page AB BA A B windows',cases)
    write('matches.tsv','mode from model book offset0 sample',hits)
    write('transfer.tsv','mode scope all_events tested_events sides windows no_unknown latin_starts free '+names,summary)
    print('patterns',len(cache))
if __name__=='__main__':run()
