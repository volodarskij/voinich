"""Enumerate every injective partial key reading six selected types in the stage 61 bank.
Usage: python3 -B enumerate_keys.py (Python standard library).
"""
import csv
import json
import os
import sys
from pathlib import Path
from collections import Counter, defaultdict

OUT = Path(__file__).resolve().parent
LEX = OUT.parents[1] / 'stage61' / 'lexicon'
os.chdir(LEX)
sys.path.insert(0,str(LEX))
from check import setup, alpha, shape, name, rows, flat, P, top, num

SEEDS = 'qokeedy qokedy oteedy qokar qotaiin qokey'.split()


def all_splits(s):
    if not s:
        yield ()
        return
    for i in (1, 2):
        if i <= len(s) and s[:i] in num:
            for tail in all_splits(s[i:]):
                yield (s[:i],)+tail


def write_tsv(filename, header, data):
    with (OUT / filename).open('w', encoding='utf8', newline='') as f:
        writer=csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(data)


def candidates(ordered, byshape):
    """Join one matching dictionary form at a time, keeping precisely compatible assignments."""
    indices=[]
    known=set()
    for w in ordered:
        shared=[i for i,t in enumerate(w) if t in known]
        index=defaultdict(list)
        for option in byshape[shape(w)]:
            index[tuple(option[i] for i in shared)].append(option)
        indices.append((w,shared,index))
        known.update(w)
    def walk(i,k):
        if i==len(ordered):
            yield k
            return
        w,shared,index=indices[i]
        for choice in index.get(tuple(k[w[j]] for j in shared),()):
            new={**k,**dict(zip(w,choice))}
            if len(set(new.values())) == len(new):
                yield from walk(i+1,new)
    yield from walk(0,{})


def decode(w,k):
    return ''.join(k[t] for t in w)


def main():
    parts=list(map(rows,json.loads(P.read_text())))
    train,test = (Counter(flat(part)) for part in parts)
    data=train+test
    group=top(flat(parts[0])+flat(parts[1]))
    lookup={name(w):w for w in group}
    seed=[lookup[s] for s in SEEDS]
    bank=Counter(sum(setup(),[]))
    byshape=defaultdict(list)
    shapes=set(map(shape,group))
    for s in sorted(bank):
        for opt in all_splits(s):
            if shape(opt) in shapes:
                byshape[shape(opt)].append(opt)
    ordered=[seed[i] for i in [5,1,0,2,3,4]]
    keys=list(candidates(ordered,byshape))
    print(len(bank),'forms;', len(keys),'partial keys;',len(set(tuple(decode(w,k) for w in seed) for k in keys)),'distinct readings')
    assert all(len(set(k.values()))==len(k) and all(decode(w,k) in bank for w in seed) for k in keys)
    assert len(set(tuple(sorted(k.items())) for k in keys))==len(keys)
    sym=sorted(keys[0])
    extra=lookup['qokeey']
    print('qokeey', Counter(decode(extra,k) for k in keys),flush=True)
    tested=[w for w in data if w not in seed and set(w)<=set(sym)]
    unseen=[w for w in tested if w not in train]
    def score(ws,counts,k):
        return sum(counts.get(w,0) for w in ws if decode(w,k) in bank)
    def results(k):
        return [score(tested,group,k),score(tested,data,k),score(unseen,test,k),sum(decode(w,k) in bank for w in unseen)]
    print('additional fully determined top50 types / occurrences',sum(w in group for w in tested),sum(group.get(w,0) for w in tested))
    print('additional fully determined types / occurrences',len(tested),sum(data[w] for w in tested))
    print('additional test-only types / occurrences',len(unseen),sum(test[w] for w in unseen))
    print('independent column maxima',list(map(max,zip(*(results(k) for k in keys)))))
    write_tsv('keys.tsv', ['id',*SEEDS,'qokeey','other_top50_hits','other_full_hits','unseen_hits','unseen_type_hits',*sym],
              ([i,*(decode(w,k) for w in [*seed,extra]),*results(k),*(k[t] for t in sym)] for i,k in enumerate(keys,1)))
    def options():
        for w,n in group.items():
            shared=[i for i,s in enumerate(w) if s in sym]
            idx=defaultdict(list)
            for opt in byshape[shape(w)]:
                idx[tuple(opt[i] for i in shared)].append(opt)
            compatible=0
            outputs=set()
            for k in keys:
                matches=[]
                for opt in idx.get(tuple(k[w[i]] for i in shared),()):
                    new={**k,**dict(zip(w,opt))}
                    if len(set(new.values()))==len(new):
                        matches.append(''.join(opt))
                compatible+=bool(matches)
                outputs.update(matches)
            yield [name(w),n,int(set(w)<=set(sym)),compatible,len(outputs),','.join(sorted(outputs)[:10])]
    opts=list(options())
    print('impossible top50 words',[(row[0], row[1]) for row in opts if not row[3]])
    print('impossible occurrences',sum(row[1] for row in opts if not row[3]))
    write_tsv('options.tsv', ['word','n','forced','compatible_keys','distinct_readings','up_to_ten_examples'],opts)


if __name__ == '__main__':
    main()
