"""Ask whether treating four starts as opaque codewords is sufficient."""
from report import endings, ending4, tsv, load, Counter, defaultdict, combinations

def split(words):
    tails=defaultdict(set)
    for w in sorted(words):
        for i in range(1,len(w)):
            tails[w[:i]].add(w[i:])
    return tails

def find(tails,minimum):
    def search(prefixes, shared, rest):
        if len(prefixes)==4:
            yield prefixes,shared
            return
        for i,x in enumerate(rest):
            if len(rest)-i<4-len(prefixes): break
            overlap=shared & tails[x] if prefixes else tails[x]
            if len(overlap)<minimum: continue
            candidates=[p for p in rest[i+1:] if len(overlap & tails[p])>=minimum] if len(prefixes)<3 else []
            yield from search((*prefixes,x),overlap,candidates)
    yield from search((),set(),[p for p in sorted(tails) if len(tails[p])>=minimum])

def ending_test(tails):
    bycode=defaultdict(list)
    for p,s in tails.items():
        for z in ending4(s):
            if len(set(endings(z)))==4:
                bycode[z].append(p)
    for z,pp in bycode.items():
        for starts in combinations(sorted(pp),4):
            common=set.intersection(*(tails[p] for p in starts))
            yield len(common),int(z[-1] in common),starts,z

def main():
    bank,ms=load()
    pool=Counter(w for words in bank.values() for w in words)
    for src,d in [('Latin',pool),('open56',ms[0]+ms[1])]:
        tails=split(d)
        free=sorted(find(tails,33),key=lambda x:-len(x[1]))
        tsv(src+'_33.tsv','starts n tails', [(','.join(p),len(ss),','.join(sorted(ss))) for p,ss in free])
        print(src,'>=33 tails',len(free),'max',len(free[0][1]),'supporting 4 structured endings',sum(bool(list(ending4(s))) for p,s in free))
        # Save only rows meeting at least one of the two follow-up conditions.
        if src=='Latin':
            total=0
            alt=[]
            for row in ending_test(tails):
                total+=1
                if row[0]>=33 or row[1]: alt.append(row)
            alt.sort(reverse=True)
            print('4 endings',total,'max',alt[:1], 'with Y',sum(a[1] for a in alt),next((x for x in alt if x[1]), None))
            tsv('blocks.tsv','tails hasY prefixes A B D Y',[(n,y,','.join(p),*z) for n,y,p,z in alt])
        if src=='open56':
            assert any(sorted(ps)==sorted(['qok','ok','ot','qot']) and ('e','ee','d','y') in list(ending4(s)) for ps,s in free)
if __name__=='__main__': main()
