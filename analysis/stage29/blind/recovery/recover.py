"""Apply one preselected decoder per accepted manuscript. No manual correction."""
from core import *

def bit(rows,r,rule):
    what,i,j,_=rule
    row=rows[r]
    if what=='same_word': return row[i]==row[j]
    if what=='different_words': return row[i]!=row[j]
    if what=='longer': return len(row[i])>len(row[j])
    if what=='shorter': return len(row[i])<len(row[j])
    if what=='no_q_prefix': return not row[i].startswith('q')
    if what=='y_suffix': return row[i].endswith('y')
    if what in ('same_last_as_previous','other_last_than_previous'):
        if r==0: return False
        same=rows[r-1][i][-1]==row[j][-1]
        return same if what=='same_last_as_previous' else not same
    raise ValueError(what)

def evaluate(num,rule,n):
    rows=load(num,n)
    b=pack(bit(rows,r,rule) for r in range(len(rows)))
    plain=decode(b,n)
    assert plain[:TRAIN]==rule[-1],(num,plain)
    return dict(bits=unpack(b,n) if check(b,n) else None,train=plain[:TRAIN],test=plain[TRAIN:])

def main():
    n=TRAIN if '--prefix-only' in sys.argv else 32
    rules=json.loads((BASE/'frozen.json').read_text())
    output={num:None for num in IDS}
    reads={}
    for num,rule in rules.items():
        res=evaluate(num,rule,n)
        output[num]=res.pop('bits')
        reads[num]=res
        print(num,repr(res))
    if n==32:
        for name,obj in [('predictions',output),('readings',reads)]:
            (BASE/f'{name}.json').write_text(json.dumps(obj,indent=2)+'\n')

if __name__=='__main__': main()
