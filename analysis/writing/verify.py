"""Verify the offline edition. --extract DIR also copies the 427 original JPEG responses into a new directory."""
import argparse, base64, json, re, hashlib, shutil, subprocess
from collections import Counter
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from dossier import HERE, ROOT, NAME, PARTS, PANELS, SOURCES, REF, T, produce, rows

if not __debug__:
    raise SystemExit('Run without -O so that verification remains enabled.')

def checked_file(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def valid_name(s):
    return bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',s))
def check_manifest():
    listing=ROOT/'SHA256SUMS.txt'
    if listing.exists():
        checked=set()
        for line in listing.read_text(encoding='utf-8').splitlines():
            value,rel=line.split('  ',1)
            p=(ROOT/rel).resolve()
            assert p.is_relative_to(ROOT) and p not in checked and p.is_file(),rel
            assert checked_file(p)==value,rel
            checked.add(p)
        print('Package checksums:',len(checked))

def chemistry(d):
    fields={r['sample']:r for r in d['fields']}
    assert set(fields)=={str(i) for i in range(1,21)}
    assert fields['16']['side']=='f116v' and all(not fields['16'][k] for k in ('panel','cx','cy','pdf_page'))
    assert len({r['pdf_page'] for r in d['fields'] if r['panel']})==17
    assert {k:r['panel'] for k,r in fields.items() if k in ('1','6','9','13')}=={'1':'f26r','6':'f47r','9':'f78r','13':'f86v3'}
    for panel,r in PANELS.items():
        for what,where in [('panel','samples_on_panel'),('side','mc_samples_on_side')]:
            assert set(r[where].split(','))-{''}=={k for k,m in fields.items() if m[what]==r[what]},(panel,what)
    elems=[r['symbol'] for r in d['elements']]
    tally={r['fig']:r for r in d['eds_check']}
    points=d['mccrone_eds']
    assert len(points)==len(tally)==len(set(r['fig'] for r in points))==30
    assert len(elems)==len(set(elems))==20 and {r['id'] for r in points}==set(fields)
    n=0
    for m in points:
        r=tally[m['fig']]
        assert r['sample']==m['id'] and m['folio']==fields[m['id']]['side']
        assert r['core']==str(int(m['id'] in ('1','6','9','13')))
        values=[]
        for el in elems:
            value=m[el+'_wt_pct']
            sigma=m[el+'_sigma_wt_pct']
            assert bool(value)==bool(sigma)
            if value:
                assert Decimal(sigma)>=0 and Decimal(value)>=0
                values.append(Decimal(value))
        assert len(values)==int(r['n_entries'])
        assert Decimal('99.98')<=sum(values)==Decimal(r['total'])<=Decimal('100.02')
        n+=len(values)
    assert n==len(d['measurements'])==316
    assert {(r['id'],r['fig'],e,r[e+'_wt_pct'],r[e+'_sigma_wt_pct']) for r in points for e in elems
            if r[e+'_wt_pct']}=={(r['sample'],r['fig'],r['symbol'],r['wt_pct'],r['sigma_wt_pct']) for r in d['measurements']}
    assert all(bool(r['main_text_hand'])==(r['core']=='1') for r in d['measurements'])
    assert all(bool(r['panel'])==(r['sample']!='16') for r in d['measurements'])
    print('McCrone: 20 samples, 17 micrograph fields, 30 spectra, 316 entries and uncertainties')

def check_edition():
    check_manifest()
    d={f.stem:rows(f.stem) for f in HERE.glob('*.tsv')}
    expect=dict(sources=114,evidence=152,panels=227,sheets=58,scans=213,letters=30,sights=43,marks=40,
                margins=46,qmarks=17,rare=15,book=9,thumbnails=204,timm=1684,source_files=247)
    for name,n in expect.items():
        t=d[name]
        assert len(t)==len({r[next(iter(r))] for r in t})==n,name
    assert len(PARTS)==15
    cited=set(REF.findall(T))
    images={}
    for name,t in d.items():
        if name.endswith('_images'):
            for r in t:
                file=r['filename']
                assert file not in images and valid_name(file) and file.endswith('.jpg')
                images[file]=r
        for r in t:
            for k in ['refs','sources']:
                if k in r:
                    assert r[k] and set(r[k].split())<=set(SOURCES),(name,r[k])
                    cited.update(r[k].split())
            if 'panel' in r and r['panel'] not in PANELS:
                assert (name,r['panel']) in [('eds_check','f116v?'),('fields',''),('measurements','')],(name,r['panel'])
            if 'loci' in r:
                assert set(r['loci'].split())<=set(PANELS)|{'f8','f26','f47','f68'}
    assert cited==set(SOURCES),cited^set(SOURCES)
    for r in d['sources']+d['source_files']+list(images.values()):
        u=urlsplit(r['url'])
        assert u.scheme=='https' and u.hostname and not any(ch.isspace() for ch in r['url']),r['url']
        if 'filename' in r:
            assert valid_name(r['filename']) and re.fullmatch('[a-f0-9]{64}',r['sha256'])
    assert not set(images).intersection(r['filename'] for r in d['source_files'])
    print('Tables:',len(d),' Sources:',len(SOURCES),' Observations:',len(d['evidence']))
    oids={r['oid']:r for r in d['scans']}
    assert len(oids)==213 and len({r['oid'] for r in d['thumbnails']})==204
    assert {r['oid'] for r in d['thumbnails']}=={k for k,v in oids.items() if v['panels']}
    assert {int(x['leaves_left']) for x in d['sheets']}=={0,1,2}
    assert sum(int(x['leaves_left']) for x in d['sheets'])==102
    for k,r in PANELS.items():
        assert set(r['oids'].split(','))=={o for o,v in oids.items() if k in v['panels'].split()},k
        assert [x['key'] for x in d['sheets'] if k in x['panels'].split()]==[r['sheet']],k
    assert sum(x['msi']=='1' for x in PANELS.values())==10
    assert {re.match(r'f(\d+)',k)[1] for k,r in PANELS.items() if r['c14_leaf']=='1'}=={'8','26','47','68'}
    for name,tab in d.items():
        if 'oid' in tab[0]:
            for r in tab:
                assert r['oid'] in oids,(name,r['oid'])
                if r.get('panel'):assert r['oid'] in PANELS[r['panel']]['oids'].split(','),(name,r['panel'])
    assert Counter(r['src'] for r in d['layout'])=={'ZL':5385,'IT':5214}
    assert len(d['strict_cells'])==len(d['context_windows'])==1402
    for r in d['mates_summary']:
        test=r['test']
        if test=='separate':continue
        cases=[v for v in d['mates_top'] if (test=='joint')==(v['side']=='joint')
               and all(v[k]==r[k] for k in ('src','parser','mode'))]
        assert len(cases)==int(r['n']) and sum(int(v['correct']) for v in cases)==int(r['correct'])
    assert len(d['order_trials'])==2880
    assert sum(x['part']=='all' for x in d['order_trials'])==960
    chemistry(d)
    md=(ROOT/(NAME+'.md')).read_text(encoding='utf-8')
    assert md==produce()
    html=(ROOT/(NAME+'.html')).read_text(encoding='utf-8')
    def data(s):
        return json.loads(html.split('<script id="'+s+'" type="application/json">',1)[1].split('</script>',1)[0])
    payload=data('data')
    assert payload.pop('sources')==SOURCES
    chapters=payload.pop('chapters')
    assert [r['title'] for r in chapters]==[r[0] for r in PARTS]
    assert all(v==d[k] for k,v in payload.items())
    cache=data('images')
    assert len(images)==427 and set(images)==set(cache)
    referenced=set()
    for name in ('letters','sights','marks','margins','qmarks','rare','book','fields','clips','thumbnails'):
        for r in d[name]:
            f=('yc_'+r['name']+'.jpg') if name=='clips' else r.get('image',r.get('source',r.get('filename')))
            addr=r.get('roi',r.get('url'))
            if name=='clips' and '_corr' not in r['name']:
                # The five wider examples retain the full-size link but embed the 720 px derivative.
                addr=addr.replace('/full/0/','/720,/0/')
            assert images[f]['url']==addr,(name,f)
            referenced.add(f)
    assert referenced==set(cache)
    for f,encoded in cache.items():
        buf=base64.b64decode(encoded,validate=True)
        assert hashlib.sha256(buf).hexdigest()==images[f]['sha256'],f
        assert buf[:2]==b'\xff\xd8' and buf[-2:]==b'\xff\xd9',f
    print('Reader: identical Markdown and data tables, 427 JPEG checksums')
    pdf=ROOT/(NAME+'.pdf')
    assert pdf.read_bytes().startswith(b'%PDF')
    if shutil.which('pdfinfo'):
        info=subprocess.check_output(['pdfinfo',str(pdf)]).decode(errors='replace')
        assert re.search(r'Pages:\s+39\b',info),info[:500]
        links=subprocess.check_output(['pdfinfo','-url',str(pdf)]).decode(errors='replace')
        assert 'file:/' not in links and len(links.splitlines())>100
        print('PDF: 39 pages,',len(links.splitlines())-1,'external link annotations')
    return cache

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--extract',type=Path,metavar='DIR')
    opts=ap.parse_args()
    cache=check_edition()
    if opts.extract:
        opts.extract.mkdir(parents=True,exist_ok=False)
        for f,r in sorted(cache.items()):
            with (opts.extract/f).open('xb') as stream:
                stream.write(base64.b64decode(r,validate=True))
        print('Extracted',len(cache),'files into',opts.extract)
    print('OK')
