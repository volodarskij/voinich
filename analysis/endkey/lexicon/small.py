"""Revisit the six original words using only the 29 units of the first attack."""
from lex import *
import os,sys,json
sys.path.insert(0,str(L.parent/'overlap'))
from shared import A,LEX,check,original,load,normalize
sys.path.insert(0,str(A/'sixprobe'/'flexible'))
cwd=Path.cwd()
try:import enumerate_keys as ek
finally:os.chdir(cwd)
NAMES=ek.SEEDS+['qokeey']
SEEDS=[tuple(re.findall('iin|ee|.',x)) for x in NAMES]
TYPES=sorted({s for word in SEEDS for s in word})
SHAPES=set(map(ek.shape,SEEDS))
def enumerate_six(words):
    idx=defaultdict(list)
    for w in sorted(words):
        if not 5<=len(w)<=12:continue
        for seq in ek.all_splits(w):
            sig=ek.shape(seq)
            if sig in SHAPES:idx[sig].append(seq)
    yield from ek.candidates([SEEDS[i] for i in [5,1,0,2,3,4]],idx)
def main():
    from source import latin
    bank=latin()
    freq,med,_=collect()
    labels={'old':bank,'paradigms':freq,'attested':{w for w,n in freq.items() if n},'medieval':{w for w,n in med.items() if n}}
    words=set(freq)|set(bank)
    print('union',len(words),flush=True)
    stats=Counter()
    out=[]
    for i,k in enumerate(enumerate_six(words)):
        choices=[ek.decode(w,k) for w in SEEDS]
        assert len(set(k.values()))==11
        flags=[int(all(w in s for w in choices[:6]))+int(all(w in s for w in choices)) for s in labels.values()]
        flags.extend(int(all(w in s or w in bank for w in choices[:6]))+int(all(w in s or w in bank for w in choices)) for s in list(labels.values())[1:])
        stats.update([(j,x) for j,x in enumerate(flags)])
        out.append([i,*[k[t] for t in TYPES],*choices,*flags])
    print('total',len(out),'six / +7',[(stats[j,1]+stats[j,2],stats[j,2]) for j in range(7)])
    write('six.tsv','id '+' '.join(TYPES+NAMES+list(labels)+['all','all_attested','all_medieval']),out)
if __name__=='__main__':main()
