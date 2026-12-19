from pathlib import Path
import sys, random, subprocess, csv, itertools, collections
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage30'))
import iv
TARGET='deusdeusmeusrespicei'
def save(file,header,rows):
    with (D/file).open('w',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(header.split());out.writerows(rows)
def matches(records):
    p=subprocess.run([D/'check'],input='\n'.join(r[-1] for r in records)+'\n',text=True,capture_output=True,check=True)
    for line in p.stdout.splitlines():
        idx,a,b,key,ok,nextsym=line.split()
        row=records[int(idx)]
        a=int(a);b=int(b)
        s=row[-1];span=s[a:b+1]
        cipher=dict(zip(key,'deusmrpic'))
        assert len(cipher)==9 and ''.join(cipher.get(c,'') for c in span)==TARGET[:19]
        assert int(ok)==(''.join(cipher.get(c,'') for c in s[a:]).startswith(TARGET))
        yield int(idx),a,b,key,int(ok),nextsym,span
def chunks(lines,rng):
    pages=collections.defaultdict(list)
    for row in lines:
        for keep,group in itertools.groupby(row.words,bool):
            ls=list(group)
            if not keep:
                pages[row.p].extend(['|']*len(ls));continue
            if rng:
                n=rng.randint(1,3)
                blocks=[ls[:n]]+[ls[i:i+3] for i in range(n,len(ls),3)]
                rng.shuffle(blocks)
                ls=itertools.chain.from_iterable(blocks)
            pages[row.p].extend(ls)
    for page,words in pages.items():
        s=''.join(words)
        for d in (1,-1):
            offset=0
            for section in s[::d].split('|'):
                if len(section)>=19:yield page,d,offset,section
                offset+=len(section)+1

def conditional(lines):
    first='qopchedyqopchedyqokchedy'
    pool=[]
    for r in lines:
        if r.hand!='3' and r.q!='T':continue
        for j in range(len(r.words)-2):
            words=r.words[j:j+3]
            if all(words):pool.append((r.name,j,r.hand,r.q,' '.join(words),first+''.join(words)))
    hit=collections.defaultdict(set)
    for idx,a,b,key,ok,nxt,span in matches(pool):
        if a==2:hit[idx].add(key)
    summary=[]
    for where,f in [('hand3',lambda r:r[2]=='3'),('quireT',lambda r:r[3]=='T'),('both',lambda r:r[2]=='3' and r[3]=='T')]:
        for outside in (False,True):
            ids=[j for j,r in enumerate(pool) if f(r) and (not outside or not r[0].startswith('f114v.'))]
            summary.append((where,int(outside),len(ids),sum(j in hit for j in ids),len({pool[j][4] for j in ids}),len({pool[j][4] for j in ids if j in hit})))
    save('conditional.tsv','group omit_f114v n success unique unique_success',summary)
    save('tails.tsv','line column0 hand quire triplet keys',[( *pool[j][:-1],','.join(sorted(keys))) for j,keys in hit.items()])
    print(summary,flush=True)
def main():
    book={v:[r for r in iv.read(v) if r.kind.startswith('P')] for v in ['ZL','IT']}
    rng=random.Random(631402)
    conditional(book['ZL'])
    totals=[];hits=[]
    for rep in range(-1,200):
        v='IT' if rep==-1 else 'ZL'
        rows=list(chunks(book[v],rng if rep>0 else None))
        results=list(matches(rows))
        for idx,a,b,key,ok,nxt,span in results:
            page,d,offset,_=rows[idx]
            hits.append((v,rep,page,d,offset+a,offset+b,key,''.join(sorted(set(span)-set(key))),ok,nxt,span))
        pages={rows[r[0]][0] for r in results}
        totals.append((v,rep,len(results),sum(r[4] for r in results),len(pages),len(pages-{'f114v'})))
        if rep<=0:print(totals[-1],hits[-len(results):][:5],flush=True)
    save('counts.tsv','edition rep keys19 keys20 pages19 other_pages19',totals)
    save('keys.tsv','edition rep page direction start end key_deusmrpic deleted reaches20 next span',hits)
    print([sum(t[j]>0 for t in totals[2:]) for j in range(2,6)],flush=True)
if __name__=='__main__':main()
