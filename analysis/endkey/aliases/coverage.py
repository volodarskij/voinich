"""Recompute all word occurrences and cross-witness agreement by line and word index."""
from samples import *
def matched(zl,it):
    return {a:[u if u==v else '' for u,v in zip(row,it[a])] for a,row in zl.items() if a in it and len(row)==len(it[a])}
def datasets():
    b={z:{r.name:r.words for r in check.c.iv.read(z) if r.kind.startswith('P')} for z in ('ZL','IT')}
    both=matched(b['ZL'],b['IT'])
    yield from sources()
    yield 'ZL_all',b['ZL']
    yield 'IT_all',b['IT']
    yield 'strict_all',both
    for p in ['f66r','f96r']:yield p,{a:words for a,words in both.items() if a.split('.')[0]==p}
def main():
    probes=[h+s for h in ['qok','ok','qot','ot'] for s in ['y','ey','eey','edy','eedy','eody','eeody','eo','eeo','ed','eed','ar','aiin']]
    probes+='keody keeody kedy kody ykeeody dyky dy'.split()
    output=[];occ=[];cases=[];suffixes=[];examples=[]
    markers={'qokeeody','qokeody'}
    for lab,rows in datasets():
        cnt=Counter(w for row in rows.values() for w in row if w and '?' not in w)
        for n in ('8','6','5'):
            heads=sorted({r['start'] for r in C if r['rows']==n})
            assert len(heads)==int(n)
            tails=sorted(set.intersection(*[{w[len(p):] for w in cnt if w.startswith(p) and len(w)>len(p)} for p in heads]))
            subset=[p+s for p in heads for s in tails]
            output.append([lab,n,len(tails),len(set(subset)),sum(cnt[w] for w in set(subset)),','.join(heads),','.join(tails)])
        for w in probes:occ.append([lab,w,cnt[w]])
        for s in ['y','ey','eey','edy','eedy','eody','eeody','eo','eeo']:
            values=[cnt[p+s] for p in ['qok','ok','qot','ot']]
            suffixes.append([lab,s,*values,sum(values)])
        for a,row in rows.items():
            if markers<=set(row):
                cases.append([lab,a,sum({x,y}==markers for x,y in zip(row,row[1:])),' '.join(row)])
            if lab=='strict_all':
                for i,w in enumerate(row):
                    if w in probes:examples.append([a,i+1,w,int(fol(a) not in skip)])
    write('coverage.tsv','dataset rows endings unique_types tokens stems shared_endings',output)
    write('counts.tsv','dataset word n',occ)
    write('insertions.tsv','dataset suffix qok ok qot ot total',suffixes)
    write('adjacent.tsv','dataset line contacts text',cases)
    write('places.tsv','line word_position word other_leaves',examples)
    for row in output:
        if row[1]=='8':print(*row[:5])
    print('both on same line, strict',[(a,n) for s,a,n,_ in cases if s=='strict_all'])
    assert {a for s,a,n,_ in cases if s=='strict_all' and n}=={'f66r.54','f96r.2'}
    assert all(n for s,w,n in occ if s=='strict' and w in [h+v for h in ['qok','ok','qot','ot'] for v in ['y','ey','eey','edy','eedy','eody','eeody']])
if __name__=='__main__':main()
