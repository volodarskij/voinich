from common import *
from concurrent.futures import ProcessPoolExecutor


def segment(s,vocab):
    # Dynamic programming over word costs and an explicit unknown-character cost.
    total=sum(vocab.values())
    cost=[0.]
    prev=[(0,False)]
    for i in range(1,len(s)+1):
        p=i-1
        best=cost[p]+5.5
        known=False
        for j in range(max(0,i-24),i):
            count=vocab.get(s[j:i],0)
            if count:
                value=cost[j]-math.log2(count/total)
                if value<best:
                    best=value
                    p=j
                    known=True
        prev.append((p,known))
        cost.append(best)
    i=len(s)
    parts=[]
    hits=0
    boundaries=set()
    while i:
        j,known=prev[i]
        if known:
            parts.append(s[j:i])
            hits+=i-j
            boundaries.update((j,i))
        else:
            parts.append('['+s[j:i]+']')
        i=j
    reading=' '.join(reversed(parts)).replace('] [','')
    assert reading.replace(' ','').replace('[','').replace(']','')==s
    return reading,hits,boundaries-{0,len(s)}


def test(case):
    winner=json.loads(Path('selected.json').read_text())[case]
    freq=freqs(case)
    parts,enc=sample(case)
    test=parts[2]
    _,loss,vocab=model(winner['lang'])
    tr=str.maketrans(EVA,winner['key'])
    def outcome(lines):
        data=extract(lines,winner['rule'],freq)
        flow=[(s[::-1] if winner['reverse'] else s).translate(tr) for s,_,_ in data]
        return score([encode(s,ABC) for s in flow],loss),flow,data
    obs,flow,records=outcome(test)
    parity=[outcome([r for r in test if int(re.search('[0-9]+',r[0])[0])%2==i])[0]['gain'] for i in range(2)]
    result=dict(case=case,rule=winner['rule'],lang=winner['lang'],
                reverse=winner['reverse'],letters=sum(map(len,flow)),
                **obs,even=parity[0],odd=parity[1])
    hidden=case.startswith('hidden')
    offset={}
    boundaries=set()
    if hidden:
        lang=case[-2:]
        truth=corpora()[1][lang]
        boundaries=set(itertools.accumulate(map(len,truth)))
        idx=0
        for row in corpus.iv.read('ZL'):
            if row.kind.startswith('P'):
                for j,w in enumerate(row.words,1):
                    if w:
                        offset[row.name,j]=idx
                        idx+=1
    right=hits=common=predicted=gold=0
    readings=[]
    aligns=[]
    for j,(s,(cipher,pos,plain)) in enumerate(zip(flow,records),1):
        split,covered,edges=segment(s,vocab)
        hits+=covered
        if hidden:
            if len(plain)==len(s):
                right+=sum(a==b for a,b in zip(s,plain))
                if not winner['reverse'] and winner['rule'] in ('first','last'):
                    start=offset[pos[0][0],pos[0][1]]
                    actual={i for i in range(1,len(s)) if i+start in boundaries}
                    common+=len(actual&edges)
                    predicted+=len(edges)
                    gold+=len(actual)
        else:
            ordered=pos[::-1] if winner['reverse'] else pos
            readings.append(dict(group=j,start='.'.join(map(str,ordered[0][:2])),
                                 end='.'.join(map(str,ordered[-1][:2])),
                                 letters=len(s),decoded=s,split=split))
            if case=='ms':
                cursor=0
                for address,index,word,chosen in ordered:
                    taken=chosen[::-1] if winner['reverse'] else chosen
                    part=taken.translate(tr)
                    assert s[cursor:cursor+len(part)]==part
                    aligns.append(dict(group=j,offset=cursor,line=address,index=index,
                                       eva=word,selected=taken,output=part))
                    cursor+=len(part)
                assert cursor==len(s)
    if not hidden:
        write(readings,case+'_output.tsv')
    if aligns:
        write(aligns,'alignment.tsv')
    if hidden:
        assert len(''.join(flow))==sum(bool(w) for _,_,ws,_ in test for w in ws)
    result.update(dictionary_letters=hits,
                  exact=right if hidden else '',
                  key_hits=sum(c.translate(tr)==p for p,c in enc.items()) if hidden else '',
                  boundary_tp=common if hidden else '',
                  boundary_pred=predicted if hidden else '',
                  boundary_true=gold if hidden else '')
    rng=random.Random(6262)
    controls=[outcome(shuffle(test,rng))[0]['gain'] for _ in range(499)]
    result.update(null_mean=float(np.mean(controls)),null_sd=float(np.std(controls)),
                  null_max=max(controls),p=(1+sum(g>=obs['gain'] for g in controls))/500)
    print(case,result,flush=True)
    return result,controls


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(test,CASES))
    write([record for record,_ in results],'test.tsv')
    write([dict(rep=i+1,**{case:results[j][1][i] for j,case in enumerate(CASES)})
           for i in range(499)],'permutations.tsv')
