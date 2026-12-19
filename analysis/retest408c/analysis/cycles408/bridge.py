"""Exact bilingual equality tests. No clipping, optional empty images, no limit on length."""
from core import *
import itertools,functools

def solutions(parts,table=None):
    if table is None:table={}
    if not parts:
        yield dict(table)
        return
    x,y=parts[0]
    # Before branching on a value, each remaining output must fit in the text.
    if not x:
        if not y:yield from solutions(parts[1:],table)
        return
    c=x[0]
    if c in table:
        z=table[c]
        if y.startswith(z):yield from solutions(((x[1:],y[len(z):]),)+parts[1:],table)
        return
    limit=(len(y)-sum(len(table.get(k,'')) for k in x))//x.count(c)
    for j in range(limit+1):
        table[c]=y[:j]
        yield from solutions(((x[1:],y[j:]),)+parts[1:],table)
    table.pop(c,None)
def apply(d,s):return ''.join(d.get(c,'?') for c in s)
def example(d):return ' '.join(x+'='+(d[x] or '-') for x in sorted(d))
def fixed(keys):
    return {} if not keys else {c:v for c,v in keys[0].items() if all(t[c]==v for t in keys)}
@functools.lru_cache(None)
def tables(parts):
    ks=list(solutions(parts))
    assert all(apply(d,x)==y for d in ks for x,y in parts)
    return ks
def bound(key):
    lengths=list(map(len,key.values()))
    return (min(lengths),max(lengths))
def compare(left,right):
    u=''.join(x for x,y in left);v=''.join(x for x,y in right)
    first,second=tables(left),tables(right)
    all_known=fixed(first)
    common=sorted(set(u)&set(v))
    code=lambda d: tuple(d[c] for c in common)
    by_sig=defaultdict(list)
    for t in second:by_sig[code(t)].append(t)
    count=Counter()
    witness=None
    for t in first:
        for h in by_sig.get(code(t),[]):
            joint=t|h
            lo,hi=bound(joint)
            count['all']+=1
            count['nonempty']+=int(lo>0)
            count['upto1']+=int(hi<=1)
            count['upto2']+=int(hi<=2)
            weight=(hi,-sum(bool(t) for t in joint.values()))
            if witness is None or weight<witness[0]:witness=weight,joint
    return (len(first),len(second),count['nonempty'],count['upto1'],count['upto2'],count['all'],witness[0][0] if witness else '',example(witness[1]) if witness else '',example(all_known),apply(all_known,v))
def test():
    # Exhaustive replacement from a literal finite alphabet as an independent test.
    pats=[''.join(u) for n in range(1,5) for u in itertools.product('ab',repeat=n)]
    texts=['','d','e','dd','de','ed','ee','ded','ddd','edd']
    n=0
    for x,y in itertools.product(pats,texts):
        words={y[i:j] for i in range(len(y)+1) for j in range(i,len(y)+1)}
        chars=sorted(set(x))
        expected=[]
        for values in itertools.product(words,repeat=len(chars)):
            k=dict(zip(chars,values))
            if apply(k,x)==y:expected.append(example(k))
        assert sorted(expected)==sorted(map(example,solutions(((x,y),))))
        n+=1
    for w in ['a','aa','','beg','de']:
        d={'X':w,'Y':'z','T':'co','U':''}
        for mode in ('XYYUT','XYU T'):
            left=((mode.replace(' ',''),apply(d,mode.replace(' ',''))),)
            right=(('XU',w),('TYY','cozz'))
            joint=list(solutions(left+right))
            assert d in joint and compare(left,right)[5]==len(joint)
    return n
def main():
    first=['oror sheey','aror sheey']
    watch=['so nim','so nimm','valsch vbren','palsch ubren','gas mich','geis milch']
    dec66=['dermusdel','dermusmel','dermussdel']
    src={ed:flat(data(ed)['f66r.82'][2]) for ed in FILES}
    hist={r['source']:r['text'] for r in read('historical.tsv') if r['locus']=='f66r.82'}
    assert hist['U']==hist['V'] and hist['V'].replace(' ','')==src['ZL']
    src['C']=hist['C'].replace(' ','')
    rows=[]
    for group,back in itertools.product((False,True),repeat=2):
        fmt=lambda x:units(x,group)[::(-1 if back else 1)]
        for source,label,sp in itertools.product(first,watch,[True,False]):
            new=fmt(source)
            left=tuple(zip(new.split(),label.split())) if sp else ((new.replace(' ',''),label.replace(' ','')),)
            for ed,der in itertools.product(src,dec66):
                target=fmt(src[ed])
                obs=compare(left,((target,der),))
                rows.append(['joined' if group else 'letters','reverse' if back else 'forward',new,label,int(sp),ed,target,der,*obs])
    write('bridge.tsv','units direction EVA116 goal116 split116 edition66 EVA66 goal66 keys116 keys66 both_nonempty both_upto1 both_upto2 both_unlimited shortest_max example fixed116 predicted66',rows)
    print('tested',len(rows),'positive settings',sum(int(r[13]>0) for r in rows),'nonempty',sum(r[10] for r in rows))
    for label in watch:
        for sp in (1,0):
            sub=[r for r in rows if r[3]==label and r[4]==sp]
            print(label,sp,sum(int(r[13]>0) for r in sub),sum(int(r[12]>0) for r in sub),max(r[13] for r in sub))
if __name__=='__main__':
    print(test(),'independent checks')
    main()
