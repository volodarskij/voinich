"""Independent counts and alignment safeguards for the published reader."""
from sample import *
from fractions import Fraction
from itertools import product,groupby
import json,hashlib,gzip,csv
def verify():
    for path in T.glob('*.sha256'):
        for row in path.read_text().splitlines():
            h,f=row.split()
            assert hashlib.sha256((T/f).read_bytes()).hexdigest()==h,f
    for ed in FILES:
        src=regular(corpus(ed))
        assert (len(src),sum(l.para for l in src))=={'ZL':(3957,707),'IT':(3956,714)}[ed]
        ch=[r for r in get('ch_cases') if r['edition']==ed and r['split']=='1' and r['scheme']=='para' and r['held']=='1' and int(r['position'])>1]
        top=lambda s:len(re.findall(r'[pf]ch',s))
        pool=lambda s:top(s)+len(re.findall(r'[kt]ech',s))
        byid={l.id:l for l in src};a=b=0
        for r in ch:
            word=r['word'];q=byid[r['locus']];j=int(r['position'])-1
            assert q.words[j]==word and q.para and q.quire not in PILOT
            cs=[]
            for field in r['comparison'].split():
                k,w=field.split('=')
                t=byid[k]
                assert t.page==q.page and not t.para and t.words[j]==w
                cs.append(pool(w))
            a+=top(word);b+=Fraction(sum(cs),len(cs))
        assert a=={'ZL':498,'IT':517}[ed]
        assert abs(float(b)-{'ZL':34.376445452,'IT':39.016824990}[ed])<.00001
        base=[r for r in get('scores') if r['edition']==ed and r['place']=='top_inner' and r['held']=='1' and r['tag'] in ('p','f')]
        wins=pairs=0
        for pg in set(r['locus'].split('.')[0] for r in base):
            sel=[r for r in base if r['locus'].split('.')[0]==pg]
            for p,f in product([float(r['k']) for r in sel if r['tag']=='p'],[float(r['k']) for r in sel if r['tag']=='f']):
                pairs+=1;wins+=int(p>f)+.5*int(p==f)
        assert [pairs,wins]=={'ZL':[1414,567.5],'IT':[1541,646.5]}[ed]
    print('matched positions, independent pair counts and locks verified')
def wordtable():
    main=get('choices')
    assert len(main)==1807 and len(set(r['EVA'] for r in main))==1049
    cs={r['EVA'] for r in get('occs')}
    for r in main:
        w=r['EVA']
        for field,p,f in [('shape','t','k'),('ordinary','k','t'),('davis','ke','te'),('other','te','ke'),('delete','','')]:
            assert r[field]==re.sub('c[pf]h|[pf]',lambda m:m[0] if len(m[0])>1 else (p if m[0]=='p' else f),w)
        if w=='fachys':assert not set(list(r.values())[5:])&cs
    check=Counter((r['EVA'],r['edition']) for r in get('occs'))
    for ed in FILES:
        ref=Counter(w for l in corpus(ed) for w in l.words if w in cs)
        assert ref==Counter({w:n for (w,source),n in check.items() if ed==source})
        assert [ref[w] for w in ('otalar','okalar','okealar','otealar','oalar')]=={'ZL':[3,4,2,0,0],'IT':[3,6,0,0,0]}[ed]
    print('five replacements at 1,807 groups and every target occurrence verified')
def figures():
    indices=get('oval_index')
    assert len(indices)==150
    assert Counter(r['sample'] for r in indices)==dict(agree=101,dispute=11,outside=36,multiple=2)
    assert len(get('oval_trials'))==8*150 and len(get('oval_frames'))==12300
    assert len(get('repeat_network'))==24300
    assert all(r['same_sign']==r['n']=='12300' and float(r['largest'])<1e-5 for r in get('repeat_error'))
    y=get('repeat_ovals')
    assert len(y)==300
    for label in ('fixed','centre'):
        ss=[r for r in y if r['series']==label]
        agree=[r for r in ss if r['sample']=='agree']
        assert Counter((r['cnn'],r['ZL']) for r in agree)=={('a','a'):64,('o','o'):31,('o','a'):5,('a','o'):1}
        assert [int(r['n_a']) for r in ss if r['number'] in ('82','116','122')]==([3,0,29] if label=='fixed' else [4,0,32])
        for r,t in zip(ss,indices):
            assert [r[k] for k in ('number','locus','EVA','sample')]==[t[k] for k in ('number','locus','EVA','sample')]
            assert r['cnn']==('a' if int(r['n_a'])>40 else 'o')
            assert r['seeds']==''.join('a' if int(r['s'+str(j)])>40 else 'o' for j in range(1,6))
            assert int(r['stable'])==int(len(set(r['seeds']+r['linear']+r['near']+r['cnn']))==1 and max(81-int(r['n_a']),int(r['n_a']))>=73)
    assert len(get('review'))==350 and len(get('repeat_pairs'))==32
    assert sum(float(r['gap_before'])<1 for r in get('repeat_pairs'))==2
    assert min(float(r['gap_after']) for r in get('repeat_pairs'))>25
    print('150 locations including 101 controls, 11 disputed readings and two series verified')
def trials():
    raw=get('artificial')
    assert {r['source']:int(r['report']) for r in raw}==dict(bare=96,expanded=96,left=81,permuted=9)
    key={r['task']:r for r in get('key')}
    ans={r['task']:r for r in get('answers')}
    assert len(key)==len(ans)==384
    with gzip.open(T/'question.tsv.gz','rt') as f:
        by=groupby(csv.DictReader(f,delimiter='\t'),lambda r:r['task'])
        for k,it in by:
            rows=list(it)
            assert all(y['observed'] in ('p','f') for y in rows)
            assert len(rows)==int(key[k]['inserted'])==int(ans[k]['items'])
            if key[k]['source'] in ('bare','expanded'):
                assert ans[k]['guessed_p']==key[k]['p_means'] and ans[k]['guessed_e']==key[k]['e']
    content=json.loads((B/'index.html').read_text().split('<script id="data" type="application/json">')[1].split('</script>')[0])
    assert len(content['forms']['ov'])==150 and len(content['forms']['words'])==1807
    assert content['forms']['ov'][121]['id']=='f72r2.5'
    for r in get('review'):
        assert content['upright'][r['id']][2][int(r['group'])-1]==[int(r[k]) for k in ('x0','y0','x1','y1')]
    print('384 controls and publication bindings verified')
if __name__=='__main__':verify();wordtable();figures();trials()
