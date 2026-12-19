from joint import *

def report():
    raw=parse()
    aggregate=defaultdict(Counter)
    levels=[]; winners=set();table=[]
    for i,(r,ns,depth,witness) in sorted(raw.items()):
        v=r['version']; c=int(r['constraints']);q=q3(r)
        assert all(x>=y for x,y in zip(ns,ns[1:]))
        for group in ('all','old' if c>=(14 if v=='ZL+' else 16) else 'new'):
            aggregate[v,group].update(dict(enumerate(ns)))
        table.append((i,v,r['collection'],r['direction'],c,*q,*ns))
        if ns[32]:
            assert len(witness)==3*ns[32]
            for j in range(0,len(witness),3):winners.add((i,*witness[j:j+3]))
    tsv('counts.tsv','id version collection direction constraints locus1 locus2 locus3 '+' '.join('pass_'+str(k) for k in range(33)),table)
    for k,res in sorted(aggregate.items()):levels.append((*k,*[res[j]for j in range(33)]))
    tsv('levels.tsv','version scope '+' '.join('pass_'+str(j) for j in range(33)),levels)
    for r in csv.DictReader(open('../readings/transfer.tsv'),delimiter='\t'):
        if r['unit']=='letter':
            check=aggregate[r['version'],'old']
            assert [int(r[k])for k in ('triples','pass_1','pass_3')]==[check[k] for k in (0,1,3)]
    data=[];seen=set();hist=defaultdict(Counter);samples=[]
    for fn in sorted(T.glob('*.keys')):
        cat=fn.stem
        s=np.fromfile(T/f'letter.{cat}.bin',dtype='i4')
        starts,letters=pickle.loads((T/f'letter.{cat}.idx').read_bytes());ix=[x[0]for x in starts]
        for x in fn.read_text().splitlines():
            i,depth,*pos=map(int,x.split());r=raw[i][0];v=r['version'];di=int(r['direction']);c=int(r['constraints'])
            key=(i,*pos[:3]);assert key not in seen;seen.add(key)
            assert len(pos)==depth+3 and cat==r['collection']
            rows=lines(v);q=q3(r);ns=dyn(v,tuple(q+[r['hold'+str(j)]for j in range(1,4)]))
            hits=[];k={};known=[];used=[]
            for j,(p,name) in enumerate(zip(pos,ns)):
                seq=rows[name];l=len(seq)
                assert p>=0 and p+l<=len(s) and all(t+l0<=p or p+l<=t for t,l0 in used)
                used.append((p,l))
                text=''.join(letters[z]for z in s[p:p+l]);assert '#' not in text
                mask=''.join(k.get(w,'_') for w in seq)
                count=l-mask.count('_');known.append(count)
                assert len(text)==l
                for a,b in zip(seq,text[::di]):assert k.setdefault(a,b)==b
                off,book=starts[bisect_right(ix,p)-1]
                hits.append((name,book,p-off+1,text,mask,count,l))
            status=int(key in winners);hist[v,'all'][depth]+=1
            if status:hist[v,'pass32'][depth]+=1
            loc='.'.join(map(str,key));config=(loc,v,cat,di,c,depth,status,ns[len(pos)] if depth<10 else '',sum(known[3:]),sum(len(rows[h])for h in ns[3:len(pos)]))
            data.append((*config,' '.join(map(str,pos))))
            if depth>=5 or status:
                for j,h in enumerate(hits,1):samples.append((*config,j,*h))
    print(len(data),hist)
    assert len(data)==sum(v[3]for k,v in aggregate.items()if k[1]=='all') and winners<=seen
    header='key version collection direction constraints joint_depth loose_32 next_locus predicted_extra extra_length'
    tsv('keys.tsv',header+' positions',sorted(data,key=lambda r:(-r[5],-r[4],r[0])))
    tsv('leaders.tsv',header+' step locus source start text predicted known length',sorted(samples,key=lambda r:(-r[5],-r[4],r[0],r[10])))
    tsv('joint_counts.tsv','version scope '+' '.join(f'pass_{j}'for j in range(11)),[(*k,*[sum(c for n,c in h.items()if n>=j)for j in range(11)])for k,h in sorted(hist.items())])
if __name__=='__main__':report()
