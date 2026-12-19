"""Enumerate every possible insertion O even if a different O tied for best."""
from five import check, LEX, json, defaultdict, Counter, load, endings, tsv, split, full_rows
from grid import ROOT, csv

def main():
    starts=[r['start'] for r in csv.DictReader((ROOT/'five.tsv').open(),delimiter='\t')]
    ms=Counter(w for p in json.loads((LEX / check.P).read_text()) for par in p for line in par.values() for w in line)
    required=sum(bool(ms[p+'eody']) for p in starts)
    bank,_=load()
    latin=Counter(w for words in bank.values() for w in words)
    new={'eo':('e','o'),'eeo':('ee','o'),'eed':('ee','d'),'eeody':('ee','o','d','y')}
    totals={s:sum(bool(ms[p+s]) for p in starts) for s in new}
    results=enumerate_transfers(split(latin),len(starts),required,new)
    print(len(results),'solutions, A+O=B for',sum(r[7] for r in results))
    print('Known contrasts',sorted(set(r[:4]+(r[5],) for r in results)))
    print('Observed',totals,'most possible',dict(zip(new,map(max,zip(*(r[8:] for r in results))))))
    tsv('follow.tsv','A B D Y fifth O n_equal_or_more merged '+' '.join(new),sorted(results))

def enumerate_transfers(tails,m,required,new):
    results=[]
    for (a,b,d,y),stem in full_rows(tails).items():
        if len(stem)<m:continue
        fifth=defaultdict(set)
        for p in stem:
            for s in tails[p]-set(endings((a,b,d,y))):
                fifth[s].add(p)
        for s,pp in sorted(fifth.items()):
            if len(pp)<m:continue
            for A,B in ((a,b),(b,a)):
                ins=defaultdict(set)
                for p in pp:
                    for suffix in tails[p]:
                        if len(suffix)>len(A+d+y) and suffix.startswith(A) and suffix.endswith(d+y):
                            ins[suffix[len(A):-len(d+y)]].add(p)
                for o,valid in sorted(ins.items()):
                    if len(valid)<required:continue
                    k={'e':A,'ee':B,'d':d,'o':o,'y':y}
                    hits=[]
                    for col,seq in new.items():
                        tr=''.join(k[v] for v in seq)
                        yes={p for p in pp if tr in tails[p]}
                        # At most m-required chosen stems may lie outside valid.
                        hits.append(min(m,len(yes & valid)+min(len(yes-valid),m-required)))
                    results.append((A,B,d,y,s,o,len(valid),A+o==B,*hits))
    return results

if __name__=='__main__': main()
