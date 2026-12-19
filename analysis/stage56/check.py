from source import *
rng=np.random.default_rng(561)
out=table('contrast.tsv','book split slot lag N hit neighbors delta null p_upper')
ex=table('hits.tsv','book rank word start middle end address slot')
for b in books:
    for row in csv.DictReader(open(D/'predictions.tsv'),delimiter='\t'):
        if row['split']!='thirds' or row['model']!='chain' or int(row['rank'])>100 or int(row[b])==0:continue
        w=row['word']
        n=0
        for r in books[b]:
            for i,v in enumerate(r.words):
                if v==w:
                    assert b!='ZL' or not r.train
                    if not r.train:
                        ex.writerow([b,row['rank'],w,*split(w,'thirds'),r.name,i+1]);n+=1
        assert n==int(row[b])
    g=runs(b,False)
    ids=np.repeat(np.arange(len(g)),list(map(len,g)))
    a=sum(g,[])
    sets=defaultdict(list)
    for i,(w,loc,slot,e) in enumerate(a):
        if not e and len(w)>=3:sets[loc,ids[i]].append(i)
    order=np.tile(np.arange(len(a),dtype=np.int32),(500,1))
    for ix in sets.values():
        if len(ix)>1:order[1:,ix]=np.array(ix)[rng.random((499,len(ix))).argsort(1)]
    ok=np.array([len(w)>=3 for w,loc,slot,e in a])
    for how,ks in [('ends',[2,2,5,10]),('thirds',[10,2,5,10])]:
        cols=[*zip(*(split(w,how) for w,loc,slot,e in a)),[w for w,loc,slot,e in a]]
        for k,col,slot in zip(ks,cols,['start','middle','end','word']):
            y=np.unique(col,return_inverse=True)[1][order].astype(np.int32)
            ix=np.arange(k+1,len(a))
            ix=ix[(ids[ix]==ids[ix-k-1])&ok[ix]&ok[ix-k]&ok[ix-k-1]&ok[ix-k+1]]
            v=[(y[:,ix]==y[:,ix-j]).mean(1) for j in [k-1,k,k+1]]
            delta=v[1]-(v[0]+v[2])/2
            out.writerow([b,how,slot,k,len(ix),v[1][0],(v[0][0]+v[2][0])/2,delta[0],delta[1:].mean(),np.mean(delta>=delta[0]-1e-10)])
