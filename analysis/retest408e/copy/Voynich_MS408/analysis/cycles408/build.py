"""Generate the Russian offline reader, data bound to the exact replay files."""
import json,re
from gallery import *
from margins import spots,spectral,more_spectral,OWNER,CROSS
import bank
from ten import fitted,targets
from after import paired
def photo_overlay():
    # Keep the source concordance intact. The browser applies a separate overlay.
    loc={}
    import math
    for r in read('study/zodiac_windows.tsv'):
        values=[int(r[k]) for k in ('image','x','y','angle','width')]
        _,x,y,angle,span=values
        s=abs(math.sin(math.radians(angle)));c=abs(math.cos(math.radians(angle)))
        w,h=span*(c+.41*s),span*(s+.41*c)
        loc[r['id']]=[values,[round(x-w/2),round(y-h/2),round(x+w/2),round(y+h/2)],[]]
    for r in read('tall/review.tsv'):
        words=loc[r['id']][2]
        assert len(words)+1==int(r['group'])
        words.append([int(r[k]) for k in ('x0','y0','x1','y1')])
    assert len(loc)==299 and sum(len(q[2]) for q in loc.values())==350
    return loc
def bearings(main):
    """Keep archived positions and expose a second, inspectable set of boxes."""
    data={s[0]:s for s in main['rows']}
    extra={};windows={};aff=defaultdict(list);cuts={}
    keys='image x y angle width height'.split()
    def values(row):
        return [float(row[k]) if k=='angle' else round(float(row[k])) for k in keys]
    for folder in ('anchors/pointers','rim/pointers','near/pointers','near/r3_all'):
        for r in read(folder+'.tsv'):
            k=r['locus'];j=int(r['group'])
            if data[k][-1][j-1][0]!=r['normalized'] and folder!='anchors/pointers':
                raise ValueError([k,j,'pointer is for a different group'])
            address=k+'/'+str(j)
            assert address not in extra
            extra[address]=values(r)
            box=[int(r[m]) for m in 'x0 y0 x1 y1'.split()]
            aff[k].append(box)
            cuts[address]=[k,j,*box]
    for r in read('rim/loci.tsv'):
        windows['f67r2.'+r['number']]=values(dict(r,image=194))
    for r in read('near/loci.tsv'):
        windows[r['locus']]=values(r)
    for name in ('near/r3_loci','near/r3_small'):
        for r in read(name+'.tsv'):
            windows['f68r3.'+r['number']]=values(r)
    boxes={}
    for addr,seq in aff.items():
        if len(seq)==len(data[addr][-1]):
            boxes[addr]=[op(z) for z,op in zip(zip(*seq),(min,min,max,max))]
    assert len(extra)==503 and len(windows)==132
    main.update(patch=list(cuts.values()),windows=windows,fragments=extra,extents=boxes)
def obj():
    from tall.publish import artwork
    sample=[r for r in read('ten_hits.tsv') if r['ed']=='IT' and r['right']=='1']
    assert len(sample)==11 and all(r['list']=='notes' for r in sample)
    del sample[4] # keep the second July, shared by both readings
    assert [r['target'] for r in sample]==targets('notes')
    tables=[dict(p.split('=') for p in r['key'].split()) for r in read('ten_maps.tsv')]
    scores=[r for r in read('tables_report.tsv')]
    hits=[[int(r['table']),r['ed'],r['page'],r['target'],r['locus'],r['context'],r['chunks'],r['cipher']] for r in read('tables_hits.tsv') if r['list']=='notes']
    main=json.loads((B/'concordance.json').read_text())
    main['upright']=photo_overlay()
    main['forms']=artwork()
    main['quires']=read('anchors/marks.tsv')
    main['isolated']=read('anchors/claims.tsv')
    main['traces']={}
    for stem,source,keys in [('S','spot/judgments','id source decision rank best page mirror kind x y angle width address note above duplicate'),('F','find/judgments','id source decision rank best page mirror kind x y angle width address note'),('A','find/arcs','id kind locus page x y angle score min_shift max_shift compact second revised')]:
        main['traces'][stem]=[{k:v[k] for k in keys.split()} for v in read(source+'.tsv')]
    main['traces']['hits']=read('spot/inspected.tsv')
    main['traces']['turn']=read('find/turn.tsv')
    assert [len(main['traces'][s]) for s in 'SFA']==[241,193,61]
    bearings(main)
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
    script=(B/'reader.js').read_text()+'\n'+(B/'tall/forms.js').read_text()
    style=(B/'reader.css').read_text()+'\n'+(B/'tall/forms.css').read_text()
    result=html.replace('/*CSS*/',style).replace('/*CODE*/',script).replace('/*RECORDS*/',data)
    assert '/*'+'RECORDS*/' not in result
    (B/'index.html').write_text(result,encoding='utf-8')
if __name__=='__main__':render()
