"""Transcribe no new chemical results. Summarize only entries printed as wt% in the 30 spectra.
A missing row is not a measured zero. Two EDS points need not cover the same constituent.
"""
from extract import readtab,write
from decimal import Decimal as D

core={'1','6','9','13'}
def run():
    data=readtab("mccrone_eds.tsv")
    notes=readtab("elements_notes.tsv")
    locations={r['sample']:r for r in readtab('fields.tsv')}
    fields={k:r['panel'] or r['side']+'?' for k,r in locations.items()}
    panels={p['panel']:p for p in readtab('panels.tsv')}
    assert len({r['fig'] for r in data})==len(data)==30 and len(fields)==20
    syms=[k.removesuffix('_wt_pct') for k in data[0] if k.endswith('_wt_pct') and 'sigma' not in k]
    assert [r['symbol'] for r in notes]==syms and len(syms)==20
    def nums(rs):return list(dict.fromkeys(r['id'] for r in rs))
    check=[];rows=[];long=[]
    for r in data:
        vals=[D(r[k+'_wt_pct']) for k in syms if r[k+'_wt_pct']]
        assert all(bool(r[k+'_wt_pct'])==bool(r[k+'_sigma_wt_pct']) for k in syms)
        assert abs(sum(vals)-D(100))<=D('0.03')
        check.append(dict(fig=r['fig'],n_entries=len(vals),total=sum(vals),sample=r['id'],panel=fields[r['id']],core=int(r['id'] in core)))
        loc=locations[r['id']]
        # A scribal attribution here is for the main writing only. Other materials can have other makers.
        hand=panels[loc['panel']]['hand'] if r['id'] in core else ''
        for el in syms:
            if not r[el+'_wt_pct']:continue
            long.append(dict(sample=r['id'],fig=r['fig'],side=loc['side'],panel=loc['panel'],
                             locus=loc['locus'],status=loc['status'],kind=r['kind'],spot=r['spot'],
                             core=int(r['id'] in core),main_text_hand=hand,symbol=el,
                             wt_pct=r[el+'_wt_pct'],sigma_wt_pct=r[el+'_sigma_wt_pct'],
                             eds_url=r['eds_url'],micrograph=loc['micro'],yale=loc['roi']))
    for note in notes:
        k=note['symbol']+'_wt_pct'
        rr=[r for r in data if r[k]]
        c=[r for r in rr if r['id'] in core];cv=[D(r[k]) for r in c]
        v=[D(r[k]) for r in rr]
        rows.append(dict(**note,n_sample=len(nums(rr)),n_points=len(rr),min_wt_pct=min(v),max_wt_pct=max(v),
                    n_core_sample=len(nums(c)),n_core_points=len(c),core_min_wt_pct=min(cv,default=''),core_max_wt_pct=max(cv,default=''),
                    samples=' '.join(nums(rr)),spectra=' '.join(r['fig'] for r in rr),
                    panels=' '.join(dict.fromkeys(fields[n] for n in nums(rr)))))
    write('elements.tsv',rows)
    write('eds_check.tsv',check)
    assert len(long)==316
    write('measurements.tsv',long)
    print('EDS',len(check),'totals',min(r['total'] for r in check),max(r['total'] for r in check),
          'entries',sum(r['n_entries'] for r in check))
if __name__=='__main__':run()
