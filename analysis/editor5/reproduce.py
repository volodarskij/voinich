"""Repeat the measurements without network access. Run from a fresh copy.
Default checks the recorded checksums. --offline rebuilds the analysis from
measurements in the archive. --raw also reads the externally stored full scans.
"""
import os,sys,subprocess,importlib
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
from sources import *
RETAIN='coverage located msi_registration msi_hash msi_alignment msi_precision msi_samples glyphs above above_scope parts boxes locations extra leaf_index loops finial plumes_scope plumes_image reverse_grid reverse hole hole_flanks unused images word_boxes'.split()
def checksum_check(path):
    errors=[]
    for line in path.read_text().splitlines():
        k,p=line.split('  ',1);file=BASE/p
        if not file.exists() or sha(file)!=k:errors.append(p)
    if errors:raise ValueError(('Different or missing files',errors))
    print('OK',path.name,len(path.read_text().splitlines()),flush=True)
def reset_sources():
    # The optional download step is separate. This function never initiates a request.
    for a in read(OUT/'coverage.tsv'):
        assert scan(a['page']).is_file()
    for a in read(OUT/'located.tsv'):
        assert sha(IN/a['clip'].split('/')[-1])==a['sha']
    for a in read(OUT/'msi_hash.tsv'):assert sha(IN/'raw'/a['file'])==a['sha256']
    for name in ('sources','locate','register','ms_points','shapes','interline','above_review','parts','rebox','extra','leaf_data','loops','finial','plume','reverse','holes'):
        print('raw',name,flush=True)
        sub={'parts':'collect','rebox':'get_boxes','loops':'build','finial':'build'}
        if name in sub:
            getattr(importlib.import_module(name),sub[name])()
        else:subprocess.run([sys.executable,str(BASE/(name+".py"))],check=True,cwd=BASE)
def analysis(raw=False):
    if raw:reset_sources()
    import classify,dark,specificity,parts,rebox,opening,leaf,loops,ms_spectrum,ms_check,above_review,matching
    import extreme,plume,sheol,finial,catalog,neighbors,validate,unused,atlas_build,wordform,plate,wordcheck,context65
    write(OUT/'zl_marks.tsv',marks())
    operations=[ms_spectrum.run,ms_check.run,classify.runs,dark.run,specificity.run,parts.analyze,rebox.summarize,opening.run,
        lambda:leaf.report(leaf.projections()),loops.run,matching.run,finial.report,extreme.run,above_review.recheck,plume.inventory,
        sheol.draw,sheol.reveal,neighbors.run]
    if raw:operations.extend([unused.build,wordform.build])
    operations.extend([validate.run,catalog.make,atlas_build.run,wordform.score,plate.render,wordcheck.run,context65.run])
    for f in operations:
        print(f.__module__+'.'+f.__name__,flush=True);f()
def counts():
    r=read(OUT/'catalog.tsv')
    assert len(r)==57
    assert Counter(t['hand']for t in r if t['group']=='core')=={'1':11,'2':9,'3':5,'4':1}
    assert sum(bool(t['RZ']) for t in r)==12
    assert sum(t['ZL']in ('corr?','erased?') for t in r)==21
    assert len({t['sid']for t in read(OUT/'coverage.tsv')})==204
    assert len(read(OUT/'above_review.tsv'))==451
    assert len(read(OUT/'images.tsv'))==127
    assert len(read(OUT/'sheol_checked.tsv'))==144
    assert len(read(OUT/'plumes_image.tsv'))==130
    assert sum(int(t['checked'])for t in read(OUT/'plumes_scope.tsv'))==5140
    assert len(read(OUT/'opening_compare.tsv'))>0
    audit=[t for t in read(OUT/'distance_audit.tsv')if t['model']=='main_mean']
    assert len(audit)==186
    assert [t['p']for t in audit if int(t['wins'])>=4]==['f65v']
    assert next(t for t in audit if t['p']=='f65v')['closest'].startswith('f66v,f66r,f57r,f41r')
    assert len([r for r in read(OUT/'line_resample.tsv') if r['model']=='main' and r['scenario'].startswith('drop')and r['first']=='f66v' and r['first4']=='4'])==6
    assert next(t['first']for t in read(OUT/'distance_audit.tsv')if t['model']=='all6' and t['p']=='f65v')=='f8r'
    assert len(read(OUT/'glyphs.tsv'))==21529
    assert sum(r['g']=='k'for r in read(OUT/'dark_samples.tsv'))==6834
    assert sum(r['g']=='k'and r['two']=='1.0'and float(r['fraction'])>0 for r in read(OUT/'dark_samples.tsv'))==2
    assert len(read(OUT/'leaf_index.tsv'))==71780
    assert sum(int(x['main']) for x in read(OUT/'word_boxes.tsv'))==169
    assert len(read(OUT/'plate.tsv'))==52
    assert [r['p']for r in read(OUT/'word_pages.tsv') if r['mode']=='grid' and r['first']=='0'][:3]==['f66v','f66r','f57r']
    assert all(r["p"]=="f66v" for r in read(OUT/"word_drop.tsv") if r["mode"]=="grid" and r["first"]=="0" and r["rank"]=="1")
    openings=read(OUT/'facing.tsv')
    diff=[r for r in openings if r['same_hand']=='0']
    assert len(openings)==68 and len(diff)==21
    assert [r['left']for r in diff if min(int(r['mean_lr']),int(r['mean_rl']))<=5]==['f65v']
    mutual=[(r['ref'],r['backward']) for r in read(OUT/'reciprocal.tsv') if r['metric']=='mean' and int(r['forward'])<=4]
    assert mutual==[('f66v','3'),('f66r','62'),('f57r','1'),('f41r','3')]
    cols={(r['source'],r['rule']):r for r in read(OUT/'shared_test.tsv')}
    for k,i,j in [('Explorer','1','21'),('ZL','1','18'),('IT','2','24')]:
        assert cols[k,'all']['rank57']==cols[k,'take40']['rank57']==i
        assert cols[k,'minus4']['rank57']==j
        assert cols[k,'at_least3']['types']=='7'
    herbs=[t for t in read(OUT/'herbal_test.tsv') if t['p']=='f65v' and t['source']in ('Explorer','IT','ZL') and t['pool']=='all']
    assert len(herbs)==6 and all(float(t['words_B'])<float(t['words_A']) for t in herbs)
    print('Key findings and denominators OK',flush=True)
def main():
    checksum_check(BASE/'design.sha256')
    args=sys.argv[1:]
    if args and args[0] in ('--offline','--raw'):analysis(args[0]=='--raw')
    counts()
    checksum_check(BASE/'output.sha256')
if __name__=='__main__':main()
