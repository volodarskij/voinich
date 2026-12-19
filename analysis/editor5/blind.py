"""Independent viewer for human comparison. No external runtime resources."""
from sources import *
from catalog import region
import base64,sys
D=BASE/'blind'
NAME='Войнич_сравнить_почерки.html'
W,H=164,128
def picks():
    group=defaultdict(lambda:defaultdict(list))
    for t in read(OUT/'leaf_index.tsv'):
        if (t['pre'],t['g'],t['post']) in {('i','n','#'),('o','k','e')}:
            group[t['p']][t['g']].append(t)
    rr=read(OUT/'reciprocal.tsv')
    sel=[];ranks={'f65v':''}
    for hand in '1235':
        ok=[r for r in rr if r['metric']=='mean'and r['hand']==hand and len(group[r['ref']]['n'])>=2 and len(group[r['ref']]['k'])>=4]
        assert len(ok)>=4
        for r in ok[:4]:
            p=r['ref'];sel.append(p);ranks[p]=r['forward']
    order=sorted(sel,key=lambda p:hashlib.sha256(('ms408.sample2.'+p).encode()).hexdigest())
    rows=[]
    for panel,p in zip('XABCDEFGHIJKLMNOP',['f65v']+order,strict=True):
        f=fol(p)
        for g,n in [('n',2),('k',4)]:
            candidates=sorted(group[p][g],key=lambda t:int(t['j']))
            for k in range(n):
                j=round((len(candidates)-1)*k/(n-1))
                r=candidates[j]
                x,y,w,h=[int(r[i])for i in ('x','y','w','h')]
                glyph=f['glyphs'][int(r['j'])]
                assert glyph[2]==[x,y,x+w,y+h]and glyph[1]==g
                b=region(p,x+w//2,y+h//2,W,H)
                assert b[0]<=x and b[1]<=y and b[2]>=x+w and b[3]>=y+h, (p,g,w,h)
                rows.append(dict(id=panel+g+str(k+1),panel=panel,g=g,p=p,hand=f['hand'],sheet=f['bifolio'],rank=ranks[p],
                        word=r['word'],reading=f['words'][glyph[0]][3],ordinal=j+1,of=len(candidates),
                        box=boxstr(glyph[2]),area=boxstr(b),url=url(p,b)))
    return rows
def download():
    from obtain import one,ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        out=list(pool.map(one,[(D/(r['id']+'.jpg'),r['url'],W,H,None)for r in picks()]))
    failures=[x for x in out if x[1]!='ok']
    print(len(out)-len(failures),'images',failures[:4],flush=True)
    assert not failures
def render(check=False):
    from plume import text_rows,IT
    lookup={name:{(t['line'],t['bare'].replace('{','').replace('}','')) for t in text_rows(path)} for name,path in [('ZL',ZL),('IT',IT)]}
    data=[];meta=[];rows=picks()
    for r in rows:
        for name,words in lookup.items():r[name]=int((r['word'].rsplit('.',1)[0],r['reading']) in words)
        path=D/(r['id']+'.jpg')
        with Image.open(path)as im:
            assert im.size==(W,H);im.verify()
        meta.append(dict(**r,sha256=sha(path)))
        data.append(dict(**r,img='data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')))
    html=(D/'form.html').read_text().replace('/*ITEMS*/[]',json.dumps(data,ensure_ascii=False,separators=(',',':')))
    if check:
        assert read(D/'sample.tsv')==[{k:str(v)for k,v in r.items()} for r in meta]
        assert (ROOT/NAME).read_text()==html
    else:
        write(D/'sample.tsv',meta)
        (ROOT/NAME).write_text(html,encoding='utf8')
    print(NAME,len(meta),len(html.encode('utf8')))
if __name__=='__main__':
    if '--get'in sys.argv:download()
    else:render('--check' in sys.argv)
