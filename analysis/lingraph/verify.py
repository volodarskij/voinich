"""Standard library checks of every displayed edge. Optionally rerun inference in isolation."""
from archive_graph import *
from tempfile import TemporaryDirectory
import sys,subprocess,shutil,os,argparse
from collections import defaultdict
import xml.etree.ElementTree as ET

def check():
    for path in D.rglob('*.sha256'):
        for line in path.read_text().splitlines():
            h,n=line.split('  ',1)
            assert hashlib.sha256((path.parent/n).read_bytes()).hexdigest()==h,n
    words,slots=inputs()
    nodes=read(D/'out/nodes.tsv')
    assert [r['label'] for r in nodes]==words
    sim=read(D/'out/similar.tsv')
    adj=read(D/'adj/edges.tsv')
    for s,ed in [('similar',''),('adjacent_ZL','ZL'),('adjacent_IT','IT')]:
        root=ET.parse(D/f'out/{s}.graphml').getroot()
        q='{http://graphml.graphdrawing.org/xmlns}'
        graph=root.find(q+'graph')
        assert graph.attrib['edgedefault']==('directed' if ed else 'undirected')
        assert [n.attrib['id'] for n in graph.findall(q+'node')]==words
        weight,=[n.attrib['id'] for n in root.findall(q+'key') if n.attrib['attr.name']=='weight']
        edges={(e.attrib['source'],e.attrib['target']):float(e.find(q+f'data[@key="{weight}"]').text) for e in graph.findall(q+'edge')}
        data=sim if not ed else [r for r in adj if r['ed']==ed]
        assert len(edges)==len(data)==len(graph.findall(q+'edge'))
        assert edges=={(r['source'],r['target']):float(r['n' if ed else 'mean']) for r in data}
    all_pairs=read(D/'out/all_pairs.tsv')
    top=defaultdict(list)
    assert len(all_pairs)==154*153//2
    for r in all_pairs:
        for col in ['zl','it']:
            for a,b in [('source','target'),('target','source')]:
                top[col,r[a]].append((-float(r[col]),r[b]))
    close={k:{w for _,w in sorted(v)[:5]} for k,v in top.items()}
    expected={(x,y) for x in words for y in words if x<y and all(y in close[c,x] and x in close[c,y] for c in ('zl','it'))}
    assert len(expected)==213 and expected=={(r['source'],r['target']) for r in sim}
    evidence=read(D/'out/evidence.tsv')
    assert Counter((r['source'],r['target']) for r in evidence)==Counter({pair:3 for pair in expected})
    for r in evidence:
        q=slots[int(r['slot'])-1]
        assert q['source']==r['original'] and r['original'] not in (r['source'],r['target'])
        for k in ('id','position','left','right','line'):assert str(q[k])==r[k]
    for ed in EDS:
        corpus=rows(ed,'test')
        for r in read(D/'out/frames.tsv'):
            if r['readings'] not in [ed,'both']:continue
            assert (r['word1'],r['word2']) in expected
            for i in '12':
                j=int(r['pos'+i])
                assert corpus[r['locus'+i]][j-2:j+1]==[r['left'],r['word'+i],r['right']]
    print('Verified the three GraphML files, mutual neighbours, all examples and matched phrases.',flush=True)

def full(dest,jobs):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    root=dest/D.relative_to(BASE)
    original=list(files())
    for p in original:
        dst=dest/p.relative_to(BASE)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if p.is_relative_to(D) and p.suffix in ('.npz','.tsv','.graphml'):continue
        shutil.copyfile(p,dst)
    commands=['test_model.py',f'run.py --jobs {jobs}','adj/run.py','adj/check.py','graph.py','frames.py',
              'valid/run.py','valid/check.py','edits/run.py','verify.py']
    if (root/'viewer.py').exists():commands.append('viewer.py')
    for cmd in commands:
        print(cmd,flush=True)
        subprocess.run([sys.executable,'-B',*cmd.split()],env=env,cwd=root,check=True)
    for p in original:
        if p.is_relative_to(D):assert p.read_bytes()==(dest/p.relative_to(BASE)).read_bytes(),p.relative_to(D)
    if 'viewer.py' in commands:assert (BASE/(TITLE+'.html')).read_bytes()==(dest/(TITLE+'.html')).read_bytes()
    print('All graph outputs reproduced byte for byte from the frozen models.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--jobs',type=int,default=3)
    opt=ap.parse_args()
    check()
    if opt.full:
        with TemporaryDirectory() as td:full(Path(td),opt.jobs)
