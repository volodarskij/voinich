"""Independent finite checks for the zodiac experiment. Quick mode needs only Python.
With --solver run small exhaustive comparisons to the integer program as well.
"""
from corpus import *
from itertools import product,combinations,permutations
from math import comb,factorial,prod,isclose
from ambiguity import ABC,titles,minimal
from factor import caps,mixed
from residual import parses
from collections import Counter as C
import random,json
def rawrows(name,items):
    source=read(name)
    assert len(source)==len(items),(name,len(source),len(items))
    for given,row in zip(source,items):
        assert tuple(given.values())==tuple(format(v,'.11g') if type(v) is float else str(v) for v in row),(name,given,row)
def protocol():
    for path in HERE.glob('*.sha256'):
        for line in path.read_text().splitlines():
            sha,name=line.split(None,1)
            assert sha==hashlib.sha256((HERE/name).read_bytes()).hexdigest(),name
def catalogue():
    g=groups()
    assert [len(g[name]) for name in ['paper','agree','one']]==[344,199,171]
    assert len(set(map(short,g['paper'])))==294 and len(set(g['agree'].values()))==177
    assert g['paper']['f70v2.14#1']=='chy' and g['agree']['f70v2.14']=='chckhhy'
    vault=cells()
    left={(w):(k,c) for (k,c),w in vault['prefix'].items()}
    right={(w):(k,c) for (k,c),w in vault['suffix'].items()}
    assert len(left)==len(right)==138 and len({u+v for u in left for v in right})==18935
    single=defaultdict(set)
    for k,w in vault['unigram'].items():single[w].add(k[1])
    paths=C()
    for r in read('literal_paths.tsv'):
        w=g[r['set']][r['id']]
        a,b=r['prefix'],r['suffix']
        assert w==r['EVA']==a+b
        x,y=left[a],right[b]
        assert [x[0],y[0],x[1]+y[1]]==[r['left_table'],r['right_table'],r['reading']]
        paths[r['set'],r['id'],a,b]+=1
    data={(r['set'],r['id']):r for r in read('literal.tsv')}
    assert len(data)==sum(map(len,g.values()))
    for r in read('literal_summary.tsv'):
        name=r['set'];pool=g[name]
        count=unique=0
        for address,word in pool.items():
            vals=[]
            for j in range(1,len(word)):
                a,b=word[:j],word[j:]
                if a in left and b in right:
                    assert paths.pop((name,address,a,b))==1
                    vals.append(left[a][1]+right[b][1])
            v=data[name,address]
            assert word==v['EVA'] and int(v['ways'])==len(vals)
            assert set(v['readings'].split())==set(vals) and set(v['single'].split())==single[word]
            count+=bool(vals);unique+=len(set(vals))==1
        assert [int(r[q]) for q in ['n','types','two','unique']]==[len(pool),len(set(pool.values())),count,unique]
        if name=='agree':assert (count,unique)==(80,78)
        if name=='paper':assert (count,unique)==(170,165)
    assert not paths
    print('299 labels, 344 replication tokens, 199 shared full readings, literal encodings verified')
def factors():
    pools=groups()|dict(mixed());excess={}
    for mode,n in [('factor',24),('unique',18)]:
        raw=read(mode+'_cuts.tsv');info=read(mode+'_summary.tsv')
        assert len(info)==n,len(info)
        for e in info:
            key=e['set'],e['units'],e['model']
            use=key[1]=='glyphs';prof=caps(use) if key[2]=='profile' else None
            expected=C(units(w,use) for w in pools[key[0]].values())
            rows=[r for r in raw if tuple(r[z] for z in ('set','units','model'))==key]
            assert len(rows)==len(expected) and {r['code']:int(r['n']) for r in rows}==expected
            z={r['code']:(r['left'],r['right']) for r in rows if r['left']}
            assert all(a and b and w==a+b for w,(a,b) in z.items())
            bank=[{v[j] for v in z.values()} for j in [0,1]]
            if prof:
                for j,limit in enumerate(prof):assert C(map(len,bank[j]))<=limit
                possible=sum(any(prof[0][i] and prof[1][len(w)-i] for i in range(1,len(w))) for w in expected)
            else:
                assert set(z)=={w for w in expected if len(w)>1}
                possible=len(z)
            covered=sum(expected[w] for w in z)
            objective=covered if prof else max(map(len,bank))
            assert [int(e[k]) for k in ('n','types','can_split','split_types','covered','left','right','objective','bound','proven')]==[sum(expected.values()),len(expected),possible,len(z),covered,*map(len,bank),objective,objective,1]
            if mode=='factor':excess[key]=parses(z)
            else:
                assert parses(z)==0 and excess[key]==int(e['old_excess'])
            if key==('agree','glyphs','free'):assert objective==(67 if mode=='factor' else 69)
    print('42 optima and bounds logged, all cuts, profile constraints and product collisions verified')
def booklets():
    cuts=minimal();g=groups();pool=g['agree']
    placements=read('assignments.tsv');codes=read('codes.tsv');answers=read('readings.tsv')
    assert [len(codes),len(answers),len(placements)]==[552,796,22]
    for setup,key in product(['ten','twelve'],['signs','months']):
        rows=[r for r in codes if (r['demo'],r['key'])==(setup,key)]
        selected={r['panel']:r['address'] for r in placements if r['demo']==setup}
        assert len(selected)==(10 if setup=='ten' else 12)
        names=titles[int(key=='months')].split()
        enc=[]
        for j in (0,1):
            t={(r['letter'],int(r['deck'])):r['output'] for r in rows if int(r['position'])==j}
            assert set(t)==set(product(ABC,[1,2,3])) and len(set(t.values()))==69
            enc.append(t)
            assert max(C(w[j] for w in names).values())<=3
        assert len(set(a+b for a in enc[0].values() for b in enc[1].values()))==69**2
        seen=set()
        for r in answers:
            if (r['demo'],r['key'])!=(setup,key):continue
            u=r['address'];seen.add(u)
            assert pg(u)==r['panel'] and pool[u]==r['EVA']
            pair=r['pair']
            assert tuple(enc[j][pair[j],int(r['deck'+str(j+1)])] for j in (0,1))==cuts[pool[u]]
            assert r['desired']==names[SIG[pg(u)]][:2]
            assert int(r['match'])==(r['desired']==pair)
            assert int(r['assigned'])==(selected.get(pg(u))==u)
            if int(r['assigned']):assert int(r['match'])
        assert seen==set(pool)
    assert factorial(10)==3628800
    print('All four 69 × 69 tables reversible, all 796 examples reconstructed')
def transfers():
    g=groups()['agree']
    summaries=read('unseen_summary.tsv');scored=read('unseen_readings.tsv')
    train=read('unseen_training.tsv');cells0=read('unseen_codes.tsv')
    assert [int(r['hit']) for r in summaries]==[0,0,0,0,1,0,0,0]
    for r in summaries:
        i=r['id'];key=r['candidate']
        examples={q['address']:q for q in scored if q['id']==i}
        known={q['address']:q for q in train if q['id']==i}
        assert set(examples)=={a for a in g if pg(a) in r['held'].split(',')}
        assert set(known)==set(g)-set(examples)
        assert [len(examples),len(known)]==[int(r['test']),int(r['train'])]
        maps=[{q['output']:q['letter'] for q in cells0 if q['id']==i and q['candidate']==key and int(q['side'])==j} for j in (0,1)]
        assert all(max(C(m.values()).values())<=3 for m in maps)
        full={x+y:(x,y,maps[0][x]+maps[1][y]) for x in maps[0] for y in maps[1]}
        assert len(full)==len(maps[0])*len(maps[1])
        words=titles[int(key=='months')].split()
        right=set();avail=0
        for a,q in (examples|known).items():
            val=full.get(glyphs(g[a]),('','',''))
            assert (q['left'],q['right'])==val[:2] and q['raw']==g[a]
            if a in examples:
                assert q[key]==val[2];avail+=bool(q[key])
                if q[key]==words[SIG[pg(a)]][:2]:right.add(pg(a))
            elif int(q['pinned']):assert val[2]==words[SIG[pg(a)]][:2]
        assert avail==int(r['split']) and len(right)==int(r['hit'])
        assert sum(int(r['random'+str(k)]) for k in range(3))==1999
    names=read('renaming.tsv')
    assert len(names)==22
    for v in names:
        assert int(v['none'])+int(v['one'])==factorial(10) and int(v['two'])==0
        if v['list']=='both':assert int(v['one'])==961680
    from recovery import experiment
    sim=experiment(read('recovery_train.tsv'))
    for data,file in zip(sim,['recovery_train.tsv','recovery_tests.tsv','recovery.tsv']):rawrows(file,data)
    ctr=[r for r in sim[-1] if r[2]!='all']
    assert [sum(z[j] for z in ctr) for j in [6,9,10,11]]==[72,20,20,72]
    print('Four withheld panel pairs rebuilt, permutation and artificial controls checked')
def distribution():
    from exact import examples
    examples()
    entries=read('parts.tsv');raw=read('mass.tsv')
    fixed={(r['set'],r['trim_o'],r['null'],r['measure']):r for r in read('conditional.tsv')}
    assert len(fixed)==224
    for r in read('exact.tsv'):
        id=r['set'],r['trim_o'],r['null']
        full=[(z['panel'],z['first'],z['last'],z['length'] if id[2]=='length' else '*') for z in entries if (z['set'],z['trim_o'])==id[:2]]
        out=C((p,l) for p,x,y,l in full)
        freq=defaultdict(C)
        for p,x,y,l in full:freq[p,l][y]+=1
        a=b=c=0;mean=0
        for (p,u,v,i),(q,x,y,j) in combinations(full,2):
            if p!=q:continue
            a+=int(u==x);b+=int(v==y);c+=int(u==x and v==y)
            if u!=x:continue
            # Closed-form expectation for every pair of slots, including cross-length pairs.
            if i==j:
                mean+=sum(comb(n,2) for n in freq[p,i].values())/comb(out[p,i],2)
            else:
                mean+=sum(n*freq[p,j][s] for s,n in freq[p,i].items())/(out[p,i]*out[p,j])
        assert [a,b,c,a+b-2*c]==[int(r[k]) for k in ('P','S','both','one')]
        mass=[v for v in raw if (v['set'],v['trim_o'],v['null'])==id]
        tally={int(v['both']):int(v['multiplicity']) for v in mass}
        n=sum(tally.values());above=sum(f for v,f in tally.items() if v>=c);below=sum(f for v,f in tally.items() if v<=c)
        assert [n,above,below]==[int(r[k]) for k in ('permutations','ge_both','ge_one')]
        assert n==prod(factorial(k) for k in out.values())
        assert isclose(sum(f*v for v,f in tally.items())/n,mean) and isclose(mean,float(r['mu_both']))
        for k,m,pvalue in [('both',mean,above/n),('one',a+b-2*mean,below/n)]:
            v=fixed[id+(k,)]
            assert isclose(float(r['p_'+k]),pvalue)
            assert isclose(float(r['mu_'+k]),m)
            assert abs(float(v['mean'])-m)<7*float(v['std'])/(19999**.5)+.0001
            assert abs(float(v['high'])-pvalue)<.021
    for r in fixed.values():
        for key,d in [('high','ge'),('low','le')]:
            assert isclose(float(r[key]),(int(r[d])+1)/20000)
    assert next(r for r in read('repeat.tsv') if r['measure']=='one')['published_null_replayed']=='355.431'
    values=defaultdict(list)
    for r in read('simulated.tsv'):
        values[r['set'],r['kind'],r['null'],r['feature']].append(r)
    for r in read('power.tsv'):
        vals=values.pop((r['set'],r['kind'],r['null'],r['feature']))
        assert len(vals)==120
        assert [sum(float(v['tail'])<=w for v in vals) for w in [.05,.0125]]==[int(r[k]) for k in ('below05','below0125')]
    assert not values
    print('Exact masses, independent expectations, 19,999-shuffle tails, 1,440 controls checked')
def mapcheck():
    from windows import adjust
    from corrections import moves
    from locations import locate,read_views,bounding
    from make_atlas import content,OUT
    from plates import folder,addresses
    rawrows('zodiac_windows.tsv',adjust(moves))
    view=read_views();rows=locate()
    rawrows('zodiac_groups.tsv',rows)
    assert len(rows)==350 and len(view)==299
    assert sum(1-v[-1] for v in view.values())==6 and sum(1-v[-2] for v in rows)==7
    expected=content()
    html=OUT.read_text()
    actual=json.loads(html.split('<script id="data" type="application/json">')[1].split('</script>')[0])
    assert expected==actual
    assert (HERE/'atlas.js').read_text() in html and (HERE/'atlas.css').read_text() in html
    import base64
    for p,(cols,n,w,h) in addresses()[0].items():
        block=html.split('.s_'+p+'{background-image:url("data:image/jpeg;base64,')[1].split('"')[0]
        path=folder/(p+'.jpg')
        assert base64.b64decode(block)==path.read_bytes()
        if '--no-photos' not in sys.argv and '--solver' not in sys.argv:
            from PIL import Image
            with Image.open(path) as im:assert im.size==(cols*w,n*h);im.verify()
    docs=(HERE.parent/'index.html').read_text()
    model=json.loads(docs.split('<script id="data" type="application/json">')[1].split('</script>')[0])
    overlay=model['upright']
    assert set(overlay)==set(view)
    # Keep the 350 old boxes in this study. Verify the eight editorial changes
    # for the reader independently by transforming the four original corners.
    from math import radians,cos,sin
    specs={'f70v2.23':[(53,165,57),(166,232,69)],
           'f71v.9':[(48,141,52),(142,187,57),(186,250,67)],
           'f72r3.7':[(26,171,56),(170,210,74),(209,279,75)]}
    fixes=core.read('tall/review.tsv')
    revised=defaultdict(list)
    for r,fix in zip(rows,fixes,strict=True):
        id,j=r[:2]
        assert id==fix['id'] and j==int(fix['group'])
        old=list(r[9:13])
        assert old==[int(fix['old'+str(k)]) for k in range(4)]
        box=old
        if id in specs:
            x,y,t,span=view[id][1:5]
            start,end,mid=specs[id][j-1]
            dh=min(108,max(.60*(end-start)+3300/span,37))/2
            vec=complex(cos(radians(t)),-sin(radians(t)))*span/300
            corners=[complex(x,y)+complex(a-150,b-59)*vec
                     for a,b in product((start,end),(mid-dh,mid+dh))]
            box=[round(fun(getattr(q,axis) for q in corners))
                 for fun,axis in product((min,max),('real','imag'))]
        assert int(fix['revised'])==(box!=old)==(id in specs)
        assert box==[int(fix[k]) for k in ('x0','y0','x1','y1')]
        revised[id].append(box)
    assert sum(int(r['revised']) for r in fixes)==8
    for id,v in view.items():
        w,h=model['files'][str(v[0]+1006000)][1:3]
        pic,box,words=overlay[id]
        assert tuple(pic)==v[:5] and list(bounding(v))==box
        assert words==revised[id]
        for x,y,r,b in [box]+words:assert 0<=x<r<=w and 0<=y<b<=h
    print('Atlas, contact sheets, all 299 signature positions and 350 group boxes checked')
def locations_overlap():
    agreed=[r for r in read('overlap_pairs.tsv') if r['ed']=='agreed']
    assert len(agreed)==66
    assert sum(int(r['C_L'])>0 and int(r['C_R'])>0 for r in agreed)==7
    assert sum(int(r['E_L'])>0 and int(r['E_R'])>0 for r in agreed)==4
    for r in read('overlap_pairings.tsv'):
        assert sum(int(r[k]) for k in ('zero','one','two'))==1485
        assert sum(int(r['adj'+str(i)]) for i in range(3))==45
    data=[r for r in read('overlap_words.tsv') if r['ed']=='agreed']
    def panels(kind,token):
        return {r['panel'] for r in data if r['token']==token and r['register']==kind}
    bulls={'f71v','f72r1'}
    assert panels('Lz','otaiin')==bulls and panels('Cc','okeodaly')==bulls
    assert len(panels('Cc','otaiin'))==7
    print('Repeated panels and context counts checked')
def solver():
    from factor import problem
    rng=random.Random(310241)
    n=0
    for i in range(16):
        # Exhaustive check of all cuts and also of the optimum under a capacity profile.
        universe=[''.join(v) for length in (2,3,4) for v in product('ab',repeat=length)]
        words=rng.sample(universe,6)
        freq=C({w:rng.randint(1,3) for w in words})
        for unique in (False,True):
            for prof in [None,[C({1:1,2:2,3:1}),C({1:2,2:1,3:1})]]:
                costs=[]
                for ix in product(*(range(0 if prof else 1,len(w)) for w in words)):
                    sel={w:(w[:j],w[j:]) for w,j in zip(words,ix) if j}
                    vault=[set(v[j] for v in sel.values()) for j in (0,1)]
                    if unique and parses(sel):continue
                    if prof:
                        if not all(C(map(len,v))<=cap for v,cap in zip(vault,prof)):continue
                        costs.append(sum(freq[w] for w in sel))
                    else:costs.append(max(map(len,vault)))
                q,model=problem(freq,prof,unique=unique)
                assert q[-1]==1 and q[-3]==(max(costs) if prof else min(costs))
                n+=1
    print('Exhaustive vs HiGHS comparisons',n)
def run():
    assert __debug__,'Run without -O'
    protocol();catalogue();factors();booklets();transfers();distribution();locations_overlap();mapcheck()
    if '--solver' in sys.argv:solver()
if __name__=='__main__':run()
