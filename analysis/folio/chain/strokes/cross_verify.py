from cross_state import *
for b in ('ZL','IT'):
    words={r.name+'.w'+str(i+1):w for r in read(b) if r.kind=='P0' for i,w in enumerate(r.words)}
    pairs=load(D/f'{b}-adjacent-pairs.tsv')
    for r in pairs:
        x=words[r['first']];y=words[r['second']]
        for s,z,k,w in [(r['source'],int(r['a']),r['left'],x),(r['target'],int(r['b']),r['right'],y)]:
            if s in 'KC': restored=k.replace('_',families[s][z])
            elif s=='Q':restored='q'*z+k
            else:restored=k+'d'*z+'y'
            assert restored==w
        r.update(word1=x,word2=y)
        if r['source']=='C' and r['target']=='Q' and r['page']=='f76v' and r['left']=='_edy' and r['right']=='okedy':print(b,r['first'],x,y)
    write(D/f'{b}-cross-examples.tsv',pairs)
    pred=load(D/f'{b}-cross-quire-predictions.tsv')
    for r in load(D/f'{b}-cross-quire-scores.tsv'):
        data=[v for v in pred if r['target'] in ('all',v['target'])]
        assert len(data)==int(r['N'])
        y=np.array([int(v['bit']) for v in data])
        def cost(name):
            p=np.array([float(v[name]) for v in data])
            return -np.log2(np.where(y,p,1-p)).mean()
        assert abs(cost('own')-cost(r['source'])-float(r['gain']))<1e-5
    print(b,len(pred),len(pairs))
