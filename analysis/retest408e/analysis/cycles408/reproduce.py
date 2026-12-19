"""Run verification or recreate the complete outputs from source inputs offline.

Usage after unpacking:
  python3 -B reproduce.py
  python3 -B reproduce.py --full [--torch-python /path/to/torch/python]
"""
from pathlib import Path
import argparse,subprocess,sys,os,time
from core import B,ROOT

# All the analytical dependencies are file or module names relative to this script.
stages = {
    'text': ['manuscript','editions','collate','gallery','margins','bridge','bridge_omit'],
    'circles':['cycles','names','nulls silent','nulls double','encrypt','pairs','variants','after','latin','ten','labels','pressure'],
    'permutations':['trials','spellings','morekeys'],
    'notes':['centers','local_points','optical','local_shape','local_check','endshape','sensor','nnshape','ascender','reverse','cross','cross2','cross3','ligature'],
    'alphabet':['bank --extract','wheel','wheel_controls','wheel_examples','twin'],
    'controls':['blind_make','blind_run','blind_run --real','blind_grade','blind2 --prepare','blind2','blind2 --evaluate','blind3 prepare','blind3 solve','blind3 grade'],
    'study':['study/'+s for s in ('corpus','biparts','exact','power','factor','unique','ambiguity','transfer','recovery','rename','overlap','windows','locations')],
    'anchors':['anchors/'+s for s in ('tally','registration','distance','shape','period','gap','color','local57','circles57','borders','scale','scale_check','angular','angular_check','edge','frames','tokens','network','localshape','pointers')],
    'find':['find/'+s for s in ('match','scan','order','sensitivity','hook','control_refs','hook2','correction','grade')],
    'spot':['spot/'+s for s in ('pilot','sweep','power','pick','tail','grade','coverage')],
    'rim':['rim/'+s for s in ('geometry','windows','survey','radial','lines','spokes','caps','frequency','lines3','sectors','layout','face','sky','pairing','colour','printing','align','tokens','ephem','fine','skycheck','freephase','names7','names_test','band')],
    'near':['near/'+s for s in ('points','dark','triangles','narrow','marks','geometry67','link','seventeen','space','merge','star_groups','origin','contact','pch','r3','r3frame')],
    'tall':['tall/'+s for s in ('pool','transfer','side','weak','outside','wordforms','make_test','solve_test','grade_test','ovals','measure','vision','read_ovals','review','recheck','vision2','correct')],
    'reader':['build','book_html','study/make_atlas','anchors/make_dial','rim/make_atlas'],
    'checks':['verify','study/check','anchors/check','find/check','spot/check','rim/check','near/check','tall/check'],
}
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full',action='store_true',help='Rebuild all analytical results, preserving experiment seeds')
    ap.add_argument('--from-stage',choices=stages,help='Resume from a stage in an existing output tree')
    ap.add_argument('--only',choices=stages,help='Only run this stage, assuming its inputs exist')
    ap.add_argument('--torch-python',default=sys.executable,help='Separate Python with NumPy and torch')
    ap.add_argument('--highs-python',default=sys.executable,help='Python with highspy 1.12.0')
    ap.add_argument('--astro-python',default=sys.executable,help='Python with pysweph 2.10.3.6 and astronomy-engine 2.1.19')
    ap.add_argument('--browser-python',help='Also test UI and regenerate PDF using this Playwright Python')
    ap.add_argument('--hashes',action='store_true',help='Verify all archive hashes after the checks')
    a=ap.parse_args()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='3',PYTHONDONTWRITEBYTECODE='1')
    start=time.monotonic()
    def task(x):
        script,*args=x.split()
        if script in ('nnshape','anchors/network','tall/vision','tall/vision2'):exe=a.torch_python
        elif script in ('study/factor','study/unique','study/transfer','study/recovery') or (script=='study/check' and '--solver' in args):exe=a.highs_python
        elif script in ('rim/ephem','rim/fine','rim/freephase','rim/skycheck'):exe=a.astro_python
        elif script in ('browser_test','print_book','study/test_atlas','study/plates','anchors/test_dial','rim/test_seven','tall/test_forms'):exe=a.browser_python
        else:exe=sys.executable
        print('>>> %4ds'%(time.monotonic()-start),x,flush=True)
        subprocess.run([exe,'-B',str(B/(script+'.py'))]+args,check=True,env=env,cwd=B)
    todo=list(stages)
    if a.only:todo=[a.only]
    elif a.from_stage:todo=todo[todo.index(a.from_stage):]
    elif not a.full:todo=['checks']
    if 'controls' in todo:
        for directory in ['challenge','challenge2','challenge3']:
            if not (B/directory/'seed.txt').is_file():raise RuntimeError('Missing locked challenge seed in '+directory)
    if 'notes' in todo or 'anchors' in todo or 'tall' in todo:
        subprocess.run([a.torch_python,'-B','-c','import torch,numpy; print(torch.__version__,numpy.__version__)'],check=True,cwd=B)
    if 'study' in todo:
        subprocess.run([a.highs_python,'-B','-c','import highspy; print("HiGHS",highspy.Highs().version())'],check=True,cwd=B)
    if 'rim' in todo:
        subprocess.run([a.astro_python,'-B','-c','import swisseph,astronomy,numpy,PIL;print(swisseph.version)'],check=True,cwd=B)
    for name in todo:
        for x in stages[name]:
            if x=='study/check' and 'study' in todo:
                task('study/check --solver')
            if x=='verify' and (a.hashes or (not a.full and not a.from_stage and not a.only and (B/'results.sha256').is_file())):
                x+=' --hashes'
            task(x)
    if a.browser_python:
        task('browser_test')
        task('tall/test_forms')
        task('study/test_atlas')
        task('anchors/test_dial')
        task('rim/test_seven')
        task('print_book --pdf')
    print('Finished in %.1f s'%(time.monotonic()-start))
if __name__=='__main__':run()
