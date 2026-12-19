from pathlib import Path
from collections import Counter
import sys,re,csv,json,subprocess,tempfile,os,unicodedata
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../../sha_repeats')
from scan import read
rows=[(a,j,w) for a,(k,ws) in read('IT').items() if a.startswith('f22r.') and k.startswith('P') for j,w in enumerate(ws,1)]
ws=[w for a,j,w in rows]
edges=[(ws.index(w),j) for j,w in enumerate(ws[:60]) if ws.index(w)!=j]
assert [(ws.index(w),j) for j,w in enumerate(ws[:72]) if ws.index(w)!=j and j>=60]==[(5,62),(7,63),(61,69),(20,71)]
fit=next(r for r in csv.DictReader(open('../out/pages_audit.tsv'),delimiter='\t') if r['case']=='IT_f22r.1' and r['errors']=='0')
d=next(json.loads(l)['text'] for l in open('../extra/books.jsonl') if json.loads(l)['id']=='sidrach').split('#')
html=Path('../extra/raw/44549.html').read_text()
request=[f'1000000 {len(edges)}']+[f'{i} {j}' for i,j in edges]
def table(fn,header,data):
    with open(fn+'.tsv','w') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(header.split());out.writerows(data)
src=[];windows=[]
for chap,idx in [(428,850),(442,868)]:
    raw=html.split(f'id="cap-{chap}"')[1].split(f'id="cap-{chap+1}"')[0]
    para=next(x for x in re.findall('<p>(.*?)</p>',raw,re.S) if len(re.findall(r'\b[IVXL]+\.',x))>=10)
    nums=re.findall(r'\b([IVXL]+)\.',para)
    assert len(nums)==24 and ' '.join(nums) in d[idx]
    a=''.join(nums)
    abc=d[851].split() if chap==428 else d[868].split()[len(nums):]
    src.append((chap,idx,len(nums),len(a),' '.join(nums),len(abc),''.join(abc)))
    request.extend([str(len(nums)),*nums])
    for step in (1,-1):
        for j in range(len(a)-59):
            t=a[::step][j:j+60]
            errors=[b+1 for u,b in edges if t[u]!=t[b]]
            windows.append((chap,step,j+1 if step==1 else len(a)-j,len(errors),' '.join(map(str,errors)),t))
    if chap==428:
        assert a[7:].lower()==fit['fit']+fit['tail']
        assert re.sub('[^a-z]','',unicodedata.normalize('NFKD',d[idx].lower()))[int(fit['offset0']):]==a[7:].lower()
        key=dict(zip(ws[:60],a[7:67]))
        table('key','word letter at',((w,c,','.join(str(j+1) for j,x in enumerate(ws[:60]) if x==w)) for w,c in key.items()))
        table('alignment','pos locus slot EVA observed frozen',((j+1,*row,a[7+j],key.get(row[2],'-')) for j,row in enumerate(rows[:74])))
        print('key',Counter(key.values()),len(key),Counter(a[7:67]))
foot=html.split('id="Footnote_1358"')[1].split('id="Footnote_1359"')[0]
footrows=re.findall('<tr>(.*?)</tr>',foot,re.S)
cells=[[x.strip(' .') for x in re.findall('<td>(.*?)</td>',row)] for row in footrows]
assert len(cells)==4
nums=list(filter(bool,cells[0]+cells[2]))
abc=cells[1]+cells[3]
assert len(nums)==20 and len(abc)==22
print('footnote',nums,len(''.join(nums)),abc)
src.append(('428_FN1358','-',len(nums),len(''.join(nums)),' '.join(nums),len(abc),''.join(abc)))
print(src,[w for w in windows if w[3]==0])
table('sources','chapter segment n symbols list abcsize abc',src)
table('windows','chapter direction first_symbol conflicts positions sequence',windows)
with tempfile.TemporaryDirectory(dir='.') as tmp:
    exe=Path(tmp)/'sim'
    subprocess.run(['g++','-std=c++17','-O3','sim.cpp','-o',exe],check=True)
    result=subprocess.check_output([exe],text=True,input='\n'.join(request))
    print(result)
    Path('control.tsv').write_text('chapter\tunit\treps\tany60\twindows60\tforward8\tany63\tany72\n'+result)
