"""Hybrid breaks on f84r and independent checks of the two kinds of transfer."""
from extension import variants
from anchor import mapping,fragment,rows,align
from transfer import relaxed, pages, M1
from common import *
def collect(name):
    with (ROOT/name).open(encoding='utf-8') as fp:
        return list(csv.DictReader(fp,delimiter='\t'))
def check_hybrid(src):
    # Keep ZL outside the five disputed rows. Only the single trigger exists.
    other={k:v for k,(t,v) in read('ZL').items() if k.startswith('f84r.') and t.startswith('P')}
    a=sum(len(other[k]) for k in list(other)[:list(other).index('f84r.22')])
    tables=[];details=[];hits={}
    for label,lines,_,_ in variants():
        groups=other.copy()
        for j,line in enumerate(lines,22):groups[f'f84r.{j}']=line
        flat,roles,events=tags(groups.values())
        assert events==[(a+3,a+22)]
        for j in range(a-40,a+4):
            seq=flat[j:j+64]; rs=roles[j:j+64]
            assert len(seq)==64 and a+23<=j+63 and j<=a+3
            links=tuple(relaxed(seq,rs))
            for rule in RULES.values():
                fx=effects(seq,rs,rule)
                assert all(seq[i]==seq[t] and fx[i]==fx[t] for i,t,d in links)
            if links not in hits:hits[links]=src.query(64,links).bit_count()
            details.append((label,j-a,len(links),hits[links]))
        records=[r for r in details if r[0]==label]
        tables.append([label,len(records),min(x[2] for x in records),max(x[2] for x in records),sum(x[3] for x in records)])
    write('hybrid_windows.tsv','split offset constraints hits',details)
    write('hybrid.tsv','split windows min_links max_links hits',tables)
    assert len(details)==704 and not sum(hits.values())
    print('Hybrid',len(details),'windows;',len(hits),'distinct sets of constraints')
def check_pairs(src):
    m=mapping()
    letter={c:src.bits(src.arr==k) for k,c in enumerate(ALPH)}
    ans=[]
    for mode in ('ZL','IT','ZL+'):
        for page,loc,flat,roles,events in pages(mode):
            if page in M1:continue
            lines=[a.split(':')[0] for a in loc]
            pairs=sorted({(lines[x],lines[p]) for x,p in events if flat[x] in m and flat[x+1] in m})
            for a,b in pairs:
                j=lines.index(a)
                k=len(lines)-lines[::-1].index(b)
                seq=flat[j:k];rs=roles[j:k]
                row=[]
                for name,rule in RULES.items():
                    fx=effects(seq,rs,rule)
                    mask=src.query(len(seq),constraints(seq,fx))
                    for i,w in enumerate(seq):
                        if w in m:mask&=letter[shift(m[w],fx[i])]>>i
                    row.append(mask.bit_count())
                ans.append((mode,a,b,*row))
    write('short.tsv','mode first second '+' '.join(RULES),ans)
    ref={(r['mode'],r['first'],r['second']):(int(r['plain_hits']),int(r['shifted_hits'])) for r in collect('pairs.tsv') if r['scope']=='two'}
    assert {(q[0],q[1],q[2]):(q[3],q[6]) for q in ans}==ref
    print('Two-line fixed, ZL IT ZL+',len(ans),np.sum([r[3:] for r in ans],axis=0))
def check_controls(src):
    samples=json.loads((ROOT/'blind/samples.json').read_text())
    for name,r in json.loads((ROOT/'blind/answers.json').read_text()).items():
        if not r['source']:continue
        flat,roles,ev=tags(samples[name])
        pos=src.offset[src.keys.index(r['source']['book'])]+r['source']['offset0']
        assert src.query(64,relaxed(flat,roles))>>pos&1
    # Fit arbitrary shifts and arbitrary new values for the same two
    # tokens after the flip, on an independent planted block.
    target=fragment()[:64]
    s=[c+'_base' for c in target]
    s[22:24]=[s[4],s[3]]
    for i,c in enumerate(target[24:],24):
        s[i]={'u':s[4],'p':s[3]}.get(c,c+'_next' if c in 'or' else c+'_base')
    assert s[25]==s[3] and s[28]==s[4]
    rr=[(0,0)]*64;rr[22:24]=[(1,0),(0,1)]
    plant=src.s.index(target)
    assert src.query(64,relaxed(s,rr))>>plant&1
    assert not (src.query(64,constraints(s,effects(s,rr,RULES['state'])))>>plant&1)
    z=rows('ZL')
    merged=[z[0],*rows('ZL+')[1:]]
    q=align(merged,fragment(),RULES['state'])
    assert len(set(r[2] for r in q[:43]))==37
    assert [r[0] for r in q if r[-2]=='miss']==[44,46,51,52,54]
    assert [r[0] for r in q if r[-2]=='ok']==[8,14,23,24,35,41]
    truth=fragment()
    stats=Counter()
    for r in collect('continuations.tsv'):
        i=int(r['start_l0'])
        j=src.offset[src.keys.index(r['book'])]+i
        t=src.s[j:j+36]
        assert t[0]=='l' and truth[23]=='l'
        if t[34-23]=='l':
            stats['L']+=1
            if t[40-23]=='s':stats['LS']+=1
        stats['>=43']+=int(r['best'])>=43
    print('Continuation control',stats)
    assert stats=={'L':66,'LS':3,'>=43':14}
    assert [len({r['page'] for r in collect('events.tsv') if r['mode']==k}) for k in ('ZL','IT','ZL+')][0]==19
    assert digest(ROOT/'common.py')==(ROOT/'before_reveal.sha256').read_text().splitlines()[2].split()[0]
    print('All checks passed')
if __name__=='__main__':
    bank=Index({k:''.join(ws) for k,ws in latin().items()})
    check_hybrid(bank);check_pairs(bank);check_controls(bank)
