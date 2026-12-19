"""Cross-check published counts and traces. No browser, compiler or network required."""
from core import *
import sys,json,hashlib,zipfile,functools,gzip
from itertools import product
from collate import must,split
from names import targets
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hashes(f,folder=None):
    if folder is None:folder=f.parent
    for ln in f.read_text().splitlines():
        if not ln:continue
        h,p=ln.split(None,1)
        assert sha(folder/p)==h,(f,p)
def dp_check():
    words=[list(s) for i in range(4) for s in product('ao?',repeat=i)]
    for x,y,c in product(words,words,[1,2]):
        # A second algorithm enumerates each minimum-cost path with its exact links.
        @functools.lru_cache(None)
        def allways(i,j):
            if i==len(x) and j==len(y):return 0,[set()]
            opts=[]
            if i<len(x):
                cost,z=allways(i+1,j);opts.append((1+cost,z))
            if j<len(y):
                cost,z=allways(i,j+1);opts.append((1+cost,z))
            if i<len(x) and j<len(y):
                cost,z=allways(i+1,j+1)
                same=x[i]==y[j]
                q={(i,j)} if same and x[i]!='?' else set()
                opts.append((cost+(0 if same else c),[p|q for p in z]))
            m=min(v[0] for v in opts)
            return m,[p for s,opts2 in opts if s==m for p in opts2]
        _,z=allways(0,0)
        assert must(x,y,c)==dict(set.intersection(*z)),(x,y,c)
    print('alignment 3200 small pairs/costs')
def reader(photos):
    rows=read('reading.tsv')
    assert len(rows)==len(set(r['locus'] for r in rows))==5386
    loc={r['locus']:r for r in rows}
    assert [sum(bool(r[k]) for r in rows) for k in FILES]==[5385,5215]
    assert sum(bool(r['ZL'] and r['IT']) for r in rows)==5214
    for ed in FILES:
        d=data(ed)
        assert set(d)=={r['locus'] for r in rows if r[ed]}
        for a,(t,raw,s) in d.items():
            value=raw.replace('<->',' / ').replace('<~>',' // ').replace('.',' ').strip()
            assert value==loc[a][ed],(ed,a,value,loc[a][ed])
        assert Counter(d[a][0] for dd in zodiac(d) for a in dd)=={'Cc':36,'Lz':299}
    cards=json.loads((B/'concordance.json').read_text())
    assert len(cards['rows'])==len(rows) and len(cards['files'])==204 and len(cards['pages'])==227
    for d,r in zip(cards['rows'],rows):
        assert [d[0],d[2],d[3]]==[r['locus'],r['ZL'],r['IT']]
        W,H=cards['files'][r['image']][1:3]
        for box in [d[4]]+[slot[-1] for slot in d[5]]:
            if box:
                x,y,u,v=box;assert 0<=x<u<=W and 0<=y<v<=H
    pg=read('pages.tsv')
    assert [sum(int(r[k]) for r in pg) for k in ['records','localized','groups','located_groups']]==[5386,5058,39020,37875]
    docs=(B/'index.html').read_text()
    contents=json.loads(docs.split('<script id="data" type="application/json">')[1].split('</script>')[0])
    assert all(contents[k]==v for k,v in cards.items())
    assert len(contents['table'])==28 and len(contents['morekeys'])==264
    assert len(contents['bands'])==6
    assert (B/'reader.js').read_text() in docs and (B/'reader.css').read_text() in docs
    for m in re.finditer(r'href="([^"$#]+)"',docs):
        relative=m[1]
        if '://' in relative or '{' in relative or relative.startswith('data:'):continue
        assert (B/relative).is_file(),relative
    assert not re.search('(?:<~>|<->)',(B/'reading.txt').read_text())
    assert [s.split()[0] for s in (B/'reading.txt').read_text().splitlines() if s.startswith('f') and '//' in s]==['f34r.'+str(i) for i in range(4,10)]
    if photos:
        from PIL import Image
        for r in read('images.tsv'):
            pic=B/r['path'];assert sha(pic)==r['sha256']
            with Image.open(pic) as im:
                assert im.size==(int(r['width']),int(r['height']))
                im.verify()
        sums={r['name']:r['sha256'] for r in read(B.parent/'stage34/samples/manifest.tsv')}
        for t in read('inputs/RIT/sources.tsv'):sums[t['local']]=t['sha256']
        assert len(contents['ms'])==7
        for link,w,h,url in contents['ms'].values():
            p=B/link
            assert sha(p)==sums[p.name]
            with Image.open(p) as im:
                orient=im.getexif().get(274,1)
                assert im.size==((h,w) if orient in (5,6,7,8) else (w,h));im.verify()
    print('reader',len(cards['pages']),'panels',len(rows),'addresses','with photos' if photos else 'coordinates only')
def agreements():
    from collate import firm
    a=read('agreement.tsv');r=read('reading.tsv');m=read('aligned_words.tsv')
    assert len(a)==len(r)==5386 and len(m)==29533
    assert [sum(int(x[k]) for x in a if int(x['parallel'])) for k in ('n_ZL','n_IT','both','full','review_sites','supported_by_all_available')]==[35764,37918,29533,1876,12934,11321]
    assert len(set(t['EVA'] for t in m))==6042
    assert sum(bool(t['LSI_checked']) for t in m)==12934
    assert sum(bool(t['LSI_checked']) and t['LSI_checked']==t['LSI_agrees'] for t in m)==11321
    edges=defaultdict(list)
    for t in m:edges[t['locus']].append((int(t['ZL_group'])-1,int(t['IT_group'])-1,t['EVA']))
    r2=read('restricted.tsv')
    for raw,agree,red in zip(r,a,r2,strict=True):
        addr=raw['locus']
        assert addr==agree['locus']==red['locus']
        z=split(raw['ZL']);t=split(raw['IT'])
        e=edges[addr];assert len(e)==int(agree['both'])
        assert all(z[i]==s==t[j] for i,j,s in e)
        chosen={i:j for i,j,s in e}
        assert chosen==firm(z,t)[2]
        assert ' '.join(s if i in chosen else '·' for i,s in enumerate(z))==red['ZL_and_IT']
    assert Counter(t['reason'] for t in read('lsi_addresses.tsv'))==dict(same=5188,address=123,rotation=14,modified=7,renumbered=6)
    assert r2[0]['ZL_and_IT']=='fachys ykal ar ataiin shol shory · y kor sholdy'
    assert r2[0]['with_Grove_or_Stolfi']=='· ykal ar · shol shory · y kor ·'
    print('collation 29533 links 11321 with archival support')
def geometry():
    records=read('radial.tsv');assert len(records)==28
    current={r['locus']:r['text'] for r in read('historical.tsv') if r['source']=='GC'}
    for r in records:assert current[r['locus']].replace(' ','.')==r['GC']
    for ed in FILES:
        d=data(ed)
        got=[r for r in read('matches.tsv') if r['edition']==ed and r['series']=='rays67']
        assert len(got)==3
        for r in got:assert flat(d[r['query']][2]) in flat(d[r['target']][2])
    assert max(int(t['n']) for t in read('rays.tsv'))==1
    assert len(read('rays.tsv'))==48
    for r in read('calendar.tsv'):
        if r['rule']=='weekday':assert int(r['consistent'])==0
    assert [(r['query'],r['target']) for r in got]==[('f67r1.8','f70v2.17'),('f67r1.13','f73r.22'),('f67r1.16','f73v.18')]
    for r in read('scores.tsv'):
        if r['series']=='ALL':assert float(r['p'])>.4 and int(r['rotations'])==288
    print('circles and positions verified')
def kn(typed):return dict(x.split('=') for x in typed.split())
def tables():
    assert len(read('keys.tsv'))==24 and max(int(r['best_n']) for r in read('keys.tsv'))==5
    assert max(int(r['best_n']) for r in read('keys.tsv') if r['list']=='months')==4
    for name in ('silent','encode','double'):
        u=read(name+'.tsv')
        assert len(u)==24 and sum(int(r['solution']) for r in u)==(name=='double')
    assert all(int(r['assignments'])==int(r['same_generated']) for r in read('planted.tsv'))
    assert sum(int(r['assignments']) for r in read('planted.tsv'))==384
    assert len(read('spellings.tsv'))==288
    assert [(r['ed'],r['list'],int(r['ten'])) for r in read('spellings.tsv') if int(r['ten'])>0]==[('IT','m0100',28),('IT','m0100',28),('ZL','m0000',264),('ZL','m0000',268)]
    assert not any(int(r['twelve']) or int(r['whole']) for r in read('spellings.tsv'))
    # Rebuild bounded strings from the original IVTFF. Check both the plaintext and address.
    for ed,f,lab in [('IT','ten_maps.tsv','m0100'),('ZL','extra_maps.tsv','m0000')]:
        d=data(ed);z=zodiac(d)
        tar=[q[k] for q in read('spellings_lists.tsv') if q['name']==lab for k in SIGNS]
        bank=[{a:flat(units(t,True)) for a,t in dd.items()} for dd in z]
        tables=read(f)
        assert len(tables)==len({r['key'] for r in tables})==({'IT':28,'ZL':264}[ed])
        for r in tables:
            k=kn(r['key']);words=r.get('witness',r.get('shapes')).split()
            if ed=='IT':assert k['q']==k['t']=='br'
            assert len(k)==len(set(''.join(words)))
            for n,(w,t) in enumerate(zip(words,tar,strict=True)):
                assert ''.join(k[ch] for ch in w)==t
                if ed=='IT':
                    assert any(w in s for s in bank[n].values())
                else:
                    a,idx=r['places'].split()[n].split('#')
                    s=bank[n][a];i=int(idx)-1
                    assert (s+(s if r['needs_wrap']=='1' and d[a][0]=='Cc' else ''))[i:i+len(w)]==w
    rr=read('tables_report.tsv')
    assert all(int(r['whole_correct'])==0 for r in rr)
    assert Counter(r['correct_pages'] for r in rr if r['ed']=='IT')=={'10':24,'11':4}
    counts=read('shuffle_joint.tsv');assert len(counts)==200 and len(read('double_shuffles.tsv'))==4800
    assert (sum(int(r['positive'])>0 for r in counts[1:]),sum(int(r['maximum'])>=28 for r in counts[1:]))==(76,24)
    assert len(read('extra_summary.tsv'))==12
    assert all(int(r['ten'])==0 for r in read('extra_summary.tsv') if r['fit']!=r['test'] and r['test']!='H')
    x=next(r for r in read('forced.tsv') if r['ed']=='IT' and r['group']=='body')
    assert (int(x['br']),int(x['units']))==(10522,156186)
    print('replayed 292 tables, 2920 names and 199 joint shuffles')
def optical():
    for t in read('stroke_scores.tsv')+read('local_scores.tsv')+read('end_scores.tsv')+read('cnn_scores.tsv'):
        a,o,ca,co=[int(t[k]) for k in ('a','o','correct_a','correct_o')]
        if a and o:assert abs(float(t['BA'])-.5*(ca/a+co/o))<1e-6
    spans=[q for q in read('cnn_answers.tsv') if q['hold']=='3' and q['model']=='mean' and q['part'].startswith('last_')]
    assert [int(r['n_o']) for r in spans if r['j']=='1']==[81]*6
    assert [int(r['n_a']) for r in spans if r['j']=='0']==[34,35,27,29,52,0]
    assert len(read('ascender_cases.tsv'))==45 and all(r['result']=='low' for r in read('ascender_cases.tsv'))
    assert len(read('ascender_blocks.tsv'))==450
    for q in read('reverse_prediction.tsv'):assert q['sheeyor_hits']=='0'
    print('spectral windows and controls verified')
def later():
    for s,target,control in [('Yale',16,4),('PSC',19,5),('PCA',4,0)]:
        a=[r for r in read('cross_rays.tsv') if r['source']==s and r['reach']=='22']
        assert Counter(r['type'] for r in a)==dict(divider=6,target=1,letter=5)
        assert [int(r['consecutive']) for r in a if r['type']=='target']==[target]
        assert max(int(r['consecutive']) for r in a if r['type']=='letter')==control
        y=[float(r['above_RIT']) for r in read('cross_center.tsv') if r['source']==s and r['type']=='target']
        assert len(y)==1 and 65<=y[0]<=68
    ranks=read('ligature.tsv')
    assert [int(z['rank']) for z in ranks if z['method']=='AB']==[3,5,129]
    assert [int(z['rank']) for z in ranks if z['method'] in ('AtoB','BtoA')]==[1]*6
    for z in read('cross_points.tsv'):
        vals=[float(z[k]) for k in ('left','right','up','down')]
        assert abs(min(vals)-float(z['minimum']))<1e-8 and abs(sum(vals)/4-float(z['mean']))<1e-8
    print('cross and other letter comparisons')
    from bridge import test,apply
    assert test()==300
    q=read('bridge.tsv')
    assert len(q)==864 and not any(int(s['both_upto2']) for s in q)
    for s in q:
        if s['example']:
            di={k:('' if v=='-' else v) for k,v in kn(s['example']).items()}
            assert apply(di,s['EVA66'])==s['goal66']
            if int(s['split116']):assert apply(di|{' ':' '},s['EVA116'])==s['goal116']
            else:assert apply(di,s['EVA116'].replace(' ',''))==s['goal116'].replace(' ','')
        if s['split116']=='1' and s['edition66'] in ('ZL','C'):assert int(s['both_unlimited'])==0
    for s in read('bridge_omit.tsv'):
        expected=0
        if s['start116']=='aror' and s['inserted']=='-':
            n=len(s['goal66'])
            expected=(n+2)*(n+1)//2
            assert s['fixed']=='C=- S=nim a=so e=- o=- r=- t=- y=-'
            for i in range(n+1):
                for j in range(i,n+1):
                    t=s['goal66']
                    d={c:'' for c in set(s['EVA66']+'arorSeey')}|dict(a='so',S='nim',k=t[:i],s=t[i:j],g=t[j:])
                    assert (apply(d,'aror'),apply(d,'Seey'),apply(d,s['EVA66']))==('so','nim',t)
        assert int(s['count'])==expected
    print('bilingual tests, 864 settings plus restored group')
def alphabets():
    from bank import load,alphabet
    bank=load()
    lex=set().union(*bank.values());bylen=defaultdict(list)
    for w in lex:bylen[len(w)].append(w)
    assert len(bank)==36 and len(lex)==51277 and sum(map(len,bank.values()))==369443
    assert {'apium','opium'}<=set(bank['macer'])
    def decoded(seed,a,b):
        return ''.join('?' if c=='?' else alphabet[(alphabet.find(c)+a+b*i)%23] for i,c in enumerate(seed))
    rows=read('wheel_fachys.tsv')
    assert len({(z['reverse'],z['start'],z['step']) for z in rows})==len(rows)==1058
    relaxed=set()
    for z in rows:
        a,b=int(z['start']),int(z['step'])
        direct=z['reverse']=='0'
        assert a in range(23) and b in range(23) and z['reverse'] in ('0','1')
        h=decoded('obikp' if direct else 'pkibo',a,b)
        assert h==z['result'] and z['hit']=='0' and h not in lex
        assert decoded('obiip' if direct else 'piibo',a,b) not in lex
        pattern='.'+h[1:] if direct else h[:-1]+'.'
        relaxed.update(w for w in bylen[5] if re.fullmatch(pattern,w))
    assert len(relaxed)==17 and {'apium','opium'}<=relaxed
    assert relaxed=={r['Latin'] for r in read('wheel_candidates.tsv') if r['skeleton']=='?bikp'}
    seen={}
    for z in read('twin_first.tsv'):
        fragment=decoded(z['rows'],int(z['start']),10)
        assert z['result']==fragment
        if fragment not in seen:
            pattern=re.compile(fragment.replace('?','.'))
            seen[fragment]=sum(bool(pattern.fullmatch(w)) for w in bylen[len(fragment)])
        assert seen[fragment]==int(z['n'])
        if z['pos']=='2':
            assert not seen[fragment] and fragment==('n?bx' if z['reset']=='word' else 'r?fb')
    for ed,n,hit,null in [('ZL',9923,1764,36),('IT',10341,1855,40)]:
        cs=[s for s in read('wheel_controls.tsv') if s['ed']==ed]
        orders=[s for s in cs if s['group']=='order']
        assert len(orders)==200 and int(orders[0]['n2'])==n and int(orders[0]['transfer'])==hit
        assert sum(int(r['transfer'])>=hit for r in orders[1:])==null
        for kind in ('complete','held'):
            assert [r['match'] for r in cs if r['group']==kind]==['1']*48
    print('Latin dictionary, 1058 settings and both next-word tests')
def hidden():
    a=read('blind3_answers.tsv')
    assert len(a)==576
    for v in read('blind3_summary.tsv'):
        selected=[x for x in a if (x['family'],x['step'])==(v['family'],v['step'])]
        assert len(selected)==24
        assert all(sum(int(x[k]) for x in selected)==int(v[k]) for k in ('accepted','unique','complete','read','written','tables'))
    no=[r for r in a if r['family'] in ('markov','original')]
    assert sum(int(v['accepted']) for v in no if v['step']=='ten')==3
    assert not any(int(v['accepted']) for v in no if v['step']!='ten')
    assert sum(int(v['read']) for v in a if v['step']=='alphabet')==14
    for stem,nread,naccept,step in [('blind',2,28,'ten_plus_two'),('blind2',20,0,'alphabet')]:
        u=[r for r in read(stem+'_summary.tsv') if r['step']==step]
        assert sum(int(r['lines_read']) for r in u if r['family'] in ('direct','variable'))==nread
        assert sum(int(r['accepted']) for r in u if r['family'] in ('local','shuffle'))==naccept
    print('all three prediction sets graded')


def main():
    if not __debug__:raise SystemExit('Run without -O')
    for f in B.glob('*.sha256'):
        if f.name not in ('results.sha256','inputs.sha256'):hashes(f,ROOT if f.name=='plan.sha256' else B)
    hashes(B/'audit_bad_rotation/samples_precheck.sha256')
    dp_check();reader('--no-photos' not in sys.argv);agreements();geometry();tables();optical();later();alphabets();hidden()
    if (B/'blind2_summary.tsv').is_file():
        for d in (B/'challenge',B/'challenge2',B/'challenge3'):
            for f in d.glob('*.sha256'):hashes(f)
        for f,n in [('blind',240),('recheck',480),('blind2',576)]:
            assert len(read(f+'_answers.tsv'))==n
        assert all(r['tables']=='0' for r in read('blind_real.tsv') if r['step']=='ten_plus_two')
        assert all(r['tables']=='0' for r in read('blind2_real.tsv'))
        print('challenge files and four manuscript splits in two versions verified')
    if '--hashes' in sys.argv:
        hashes(B/'results.sha256')
        if '--no-photos' not in sys.argv:hashes(B/'inputs.sha256',ROOT)
        print('SHA-256 manifest verified')
if __name__=='__main__':main()
