"""Generate the Russian offline reader, data bound to the exact replay files."""
import json,re
from gallery import *
from margins import spots,spectral,more_spectral,OWNER,CROSS
import bank
from ten import fitted,targets
from after import paired
def obj():
    sample=[r for r in read('ten_hits.tsv') if r['ed']=='IT' and r['right']=='1']
    assert len(sample)==11 and all(r['list']=='notes' for r in sample)
    del sample[4] # keep the second July, shared by both readings
    assert [r['target'] for r in sample]==targets('notes')
    tables=[dict(p.split('=') for p in r['key'].split()) for r in read('ten_maps.tsv')]
    scores=[r for r in read('tables_report.tsv')]
    hits=[[int(r['table']),r['ed'],r['page'],r['target'],r['locus'],r['context'],r['chunks'],r['cipher']] for r in read('tables_hits.tsv') if r['list']=='notes']
    main=json.loads((B/'concordance.json').read_text())
    main.update(cal=CAL,ms=spectral(),additions=spots(),targets=targets('notes'),sig=list(SIG.values()),table=tables,score=scores,hits=hits,
        cr=CRIBS,examples=sample,paired=paired(),figs=FIGURES,rays=RAYS,pipes=PIPES,rad=read('radial.tsv'),blocks=read('fixed_readings.tsv'))
    main['stable']={r['locus']:[r['ZL_and_IT'],r['with_Grove_or_Stolfi']] for r in read('restricted.tsv')}
    hist=defaultdict(list)
    for r in read('historical.tsv'):
        if r['source']=='H':continue
        hist[r['locus']].append([r['source'],r['text']])
    main['history']=hist
    main['shift']={r['new']:[r['LSI'],r['reason']] for r in read('lsi_addresses.tsv') if r['reason']!='same'}
    closeups=[*read('centers.tsv'),*(r for r in read('local_points.tsv') if r['label']=='?')]
    sens=read('local_sensitivity.tsv')
    main['optics']=[[r['locus'],[199,*[float(r[k]) for k in ('x','y','angle')],49],
                     next(int(t['n_o']) for t in sens if t['locus']==r['locus'] and t['model']=='ridge')] for r in closeups]
    outs=[r for r in read('cnn_answers.tsv') if r['model']=='mean' and r['hold']=='3' and r['part'].startswith('last_')]
    main['bands']=[]
    for src in ['photo',1,4,6,7,15]:
        a,b=[r for r in outs if r['part']=='last_'+str(src)]
        main['bands'].append(['Йель' if src=='photo' else 'RIT '+str(src).zfill(3),a['center'],a['n_a'],b['center'],b['n_o']])
    main['ms'].update(more_spectral())
    main.update(owner=OWNER,cross=CROSS,lexicon=sorted(set().union(*bank.load().values())))
    main['morekeys']=[dict(p.split('=') for p in r['key'].split()) for r in read('extra_maps.tsv')]
    assert tables[0]==fitted()
    return main
def render():
    data=json.dumps(obj(),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(B/'reader.template').read_text()
    script=(B/'reader.js').read_text()
    result=html.replace('/*CSS*/',(B/'reader.css').read_text()).replace('/*CODE*/',script).replace('/*RECORDS*/',data)
    assert '/*'+'RECORDS*/' not in result
    (B/'index.html').write_text(result,encoding='utf-8')
if __name__=='__main__':render()
