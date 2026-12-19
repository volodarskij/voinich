"""Build the portable viewer, validating every index against the line transcription."""
from package import HERE as D,BASE,TITLE
import csv,json,sys
sys.path.insert(0,str(D.parent/'reverse'))
from corpus import pages

def rows(path):
    with (D/path).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def payload(ed):
    current=json.loads((D/'data'/f'{ed}.json').read_text())
    scores={(r['page'],int(r['para'])):r for r in rows('out/'+ed+'.tsv')}
    mapping='1234' if ed=='ZL' else next(r['mapping'] for r in rows('../paragraphs/results/agreement.tsv') if r['scope']=='0')
    source={p['id']:p['lines'] for p in pages(ed) if p['q']=='T'}
    aligned={(r['page'],int(r[ed.lower()])):int(r['it' if ed=='ZL' else 'zl'])
             for r in rows('../paragraphs/alignment/pairs.tsv') if r['strict']=='1'}
    pp={}
    line_map={}
    for r in current:
        p,i=r['page'],r['para']
        start=next(k for k,l in enumerate(source[p]) if l['id']==r['start'])
        lines=source[p][start:start+r['lines']]
        for l in lines:line_map[l['id']]=(p,i,l['words'])
        assert lines[-1]['id']==r['end']
        rec=dict(s=int(mapping[r['label']-1]),match=aligned.get((p,i)),text=r['text'],
                 ids=[l['id'] for l in lines],words=r['words'])
        if i>1:
            z=scores[p,i]
            def delta(a,b):
                return round(float(z[a])-float(z[b]),6) if z[b] else None
            def values(k):return [round(float(x),6) for x in z[k].split()]
            def alignedq(k):
                y=values('p_'+k)
                return [y[mapping.index(s)] for s in '1234']
            rec.update(w=values('attn'),order=alignedq('order'),bag=alignedq('bag'),mix=alignedq('mix'),
                  gain=[delta('order','bag'),delta('order','shuffle'),delta('mix','hmm')])
        pp.setdefault(p,[]).append(rec)
    assert sum(bool(a['match']) for g in pp.values() for a in g)==264
    mm={}
    for r in rows('motifs/hits.tsv'):
        if not r['редакция'].startswith(ed):continue
        m=r['мотив']
        page,a,b=r['страница'],int(r['с_абзаца']),int(r['до_абзаца'])
        assert ''.join(str(v['s']) for v in pp[page][a-1:b])==r['метки']
        mm.setdefault(m,[]).append([page,a,b])
    ab={'T':[],'outside':[]}
    for r in rows('direction/'+ed+'_check.tsv'):
        p,i,ws=line_map[r['line']]
        k=int(r['slot'])-1
        assert p==r['page'] and int(r['para'])==i and ws[k:k+2]==[r['a'],r['b']]
        v=pp[p][i-1]
        l=v['ids'].index(r['line'])
        assert v['text'][l].split()[k:k+2]==ws[k:k+2]
        pr=[round(float(r[t]),7) for t in ('form','single','joint')]
        assert (pr[2]>.5)==(float(r['joint'])>.5)
        ab[r['source']].append([p,i,l,k,*pr])
    return dict(pages=pp,motifs=mm,examples=ab)
if __name__=='__main__':
    data={ed:payload(ed) for ed in ('ZL','IT')}
    doc=(D/'template.html').read_text().replace('___DATA___',json.dumps(data,ensure_ascii=False,separators=(',',':')))
    (BASE/(TITLE+'.html')).write_text(doc)
