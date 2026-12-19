from hands import *
for book in ('ZL','IT'):
    labels=load(D/f'{book}-hand-normalized.tsv')
    key={(r['loc'],int(r['unit'])):r for r in labels if r['family']!='S'}
    counts=defaultdict(Counter)
    for r in labels:counts[r['hand'],r['lang'],r['family']][int(r['z'])]+=1
    write(D/f'{book}-hand-counts.tsv',[dict(hand=h,lang=l,family=f,N=c.total(),n1=c[1],rate=c[1]/c.total()) for (h,l,f),c in sorted(counts.items())])
    lines=[]
    for r in read(book):
        if r.kind!='P0':continue
        normal=[];bits=[];canonical=[];base=[]
        for j,w in enumerate(r.words):
            word=r.name+'.w'+str(j+1)
            k,b=encode(w)
            stream=[];choice=[];text=[];restored=[]
            for pos,f in enumerate(k,1):
                if f not in families or r.hand=='-':
                    text.append(f);restored.append(f)
                    continue
                row=key[word,pos]
                v=int(row['canonical']);e=int(row['residual'])
                choice.append(str(v));stream.append(str(e))
                text.append(families[f][v]);restored.append(families[f][v^e])
            if r.hand!='-':assert ''.join(restored)==w
            base.append(''.join(k) or '?')
            normal.append(''.join(text) if w and r.hand!='-' else '?')
            bits.append(''.join(stream) or '-');canonical.append(''.join(choice) or '-')
        def merge(v):return ''.join(s+(r.cuts[i] if i<len(r.cuts) else '') for i,s in enumerate(v))
        lines.append(dict(line=r.name,hand=r.hand,lang=r.lang,raw=r.raw,base=merge(base),normalized=merge(normal),canonical=' '.join(canonical),residual=' '.join(bits)))
    write(D/f'{book}-hand-lines.tsv',lines)
    print(book,len(lines))
    for r in load(D/f'{book}-hand-scores-hand.tsv'):
        if r['family'] in 'CK':
            print(r['family'],r['group'],r['N'],round(float(r['unseen_base'])-float(r['unseen_raw' if r['family']=='C' else 'unseen_centered']),5))
