"""Audit every known and free position from f84r.22 to the paragraph break."""
from common import *
from itertools import product
PHRASE='arborisstella'
def fragment():
    b=''.join(latin()['pliny_XVIII'])
    assert b.count(PHRASE)==1
    k=b.index(PHRASE)
    s=b[k:k+80]
    assert s.startswith('arborisstellaaliisarcaslapidum') and '#' not in s
    return s
def rows(mode):
    src=read(mode)
    return [src[f'f84r.{no}'][1] for no in range(22,27)]
def mapping():
    seq=rows('ZL')[0]
    assert rows('IT')[0]==seq
    m=dict(zip(seq,PHRASE))
    assert len(m)==12 and ''.join(m[w] for w in seq)==PHRASE
    return m
def align(lines,src,rule):
    flat,roles,ev=tags(lines)
    add=effects(flat,roles,rule)
    base={};output=[]
    loc=[(k,i+1) for k,line in enumerate(lines,22) for i in range(len(line))]
    for j,(w,d,a,(line,i)) in enumerate(zip(flat,add,src,loc)):
        seen=w in base
        base.setdefault(w,shift(a,-d))
        want=shift(base[w],d)
        status='fit' if not seen else 'ok' if want==a else 'miss'
        if line==22:stage='seed'
        elif (line,i) in [(23,10),(23,11)]:stage='selected'
        elif line==23 and i<10:stage='bridge'
        else:stage='after'
        output.append([j+1,f'f84r.{line}:{i}',w,base[w],d if d<=11 else d-N,want if seen else '.',a,status,stage])
    return output
def audit():
    src=fragment();m=mapping()
    write('key.tsv','group letter',m.items())
    details=[];stats=[];vars=[]
    def record(label,lines,name):
        out=align(lines,src,RULES[name])
        misses=[x for x in out if x[-2]=='miss']
        after=[x for x in out if x[-1]=='after' and x[-2]!='fit']
        first=misses[0] if misses else ['','','','','','','']
        result=[len(out),first[0],first[1],first[2],first[5],first[6],sum(x[-2]=='ok' for x in after),len(after),len(misses)]
        return out,result
    for mode in ('ZL','IT','ZL+'):
        for name in RULES:
            out,r=record(mode,rows(mode),name)
            stats.append([mode,name,*r]);details.extend([mode,name,*x] for x in out)
    # First comma otar,dar must remain a break to fit the 13-letter seed.
    with SOURCE.open(encoding='utf-8') as fp:
        raw=[x['ZL'] for x in csv.DictReader(fp,delimiter='\t') if x['locus'] in {f'f84r.{i}' for i in range(22,27)}]
    assert [s.count(',') for s in raw]==[1,1,2,1,0]
    for bits in product([0,1],repeat=4):
        b=iter((1,*bits))
        lines=[words(re.sub(',',lambda _:'.' if next(b) else '',s)) for s in raw]
        assert lines[0]==rows('ZL')[0]
        if all(bits): assert lines==rows('ZL')
        for name in RULES:
            out,r=record('split',lines,name)
            vars.append([''.join(map(str,bits)),name,*r])
    header=' model length first_error place group expected actual right_after known_after total_errors'
    write('alignments.tsv','mode model pos address word base delta predict actual status stage',details)
    write('anchor.tsv','mode'+header,stats)
    write('splits.tsv','split'+header,vars)
    for r in stats:print(*r)
    print('variants',Counter((row[3],row[4]) for row in vars if row[1]=='flip'))
def grid():
    # 13 whole letters bounded by Latin words, qokeedy twice and dar twice.
    zl=rows('ZL');it=rows('IT')
    assert all(lines[1][9:11]==['shedy','ol'] for lines in (zl,it))
    counts=Counter();examples=[]
    for book,ws in latin().items():
        text=''.join(ws)
        ends={0};p=0
        for w in ws:p+=len(w);ends.add(p)
        for i in sorted(ends):
            if i+13 not in ends or i+24>len(text):continue
            s=text[i:i+80]
            if '#' in s[:24] or s[6]!=s[7] or s[12]!=s[13]:continue
            a,b=delta(s[4],s[22]),delta(s[3],s[23])
            assert shift(s[4],a)+shift(s[3],b)==s[22:24]
            n=0
            for c in s:
                if c=='#':break
                n+=1
            def span(lines):
                arr=align(lines,s[:n],(a,b,False))
                return next((r[0]-1 for r in arr if r[-2]=='miss'),len(arr))
            z,t=span(zl),span(it)
            assert z>=24 and t>=24
            counts[a,b]+=1
            examples.append([book,i,s[:13],s[4]+s[3],s[22:24],a,b,z,t])
    assert sum(row[2]==PHRASE and row[5:7]==[1,-3] for row in examples)==1
    write('starts.tsv','book offset0 phrase before required d_left d_right ZL_prefix IT_prefix',examples)
    write('shifts.tsv','left right starts',((a,b,counts[a,b]) for a in range(-11,12) for b in range(-11,12)))
    print('starts, different shifts, +1 -3, 0 0:',len(examples),len(counts),counts[1,-3],counts[0,0])
    print('ZL/IT prefixes',Counter(x[-2] for x in examples),Counter(x[-1] for x in examples))
if __name__=='__main__':audit();grid()
