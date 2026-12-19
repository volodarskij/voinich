from experiment import *
import base64, json, zipfile, hashlib
def encode(data):return base64.b64encode(data).decode('ascii')
def build():
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as archive:
        data=json.loads(archive.read("data/v1/folio/f76r.json"))
    img=(B.parent/'stage38/cache/f76r.jpg').read_bytes()
    assert hashlib.sha256(img).hexdigest()=='39d264ab4e6fbb9cad1de45b7efedb6f4b9cb497cb587214926fcbaf6590ec68'
    wes={(w[0]):w for w in data['words']}
    forms='chedy cheedy shedy sheedy'.split()
    cnt=defaultdict(Counter)
    for r in iv.read('ZL'):
        if r.kind.startswith('P'):cnt[r.p].update(r.words)
    save('four.tsv',[dict(page=p,**{w:c[w] for w in forms}) for p,c in cnt.items() if all(c[w] for w in forms)])
    out=[]
    for mode,spec in enumerate([[(11,4),(26,10),(2,8),(23,1)],[(11,4),(35,9),(53,3),(2,8)]]):
        for i,(row,j) in enumerate(spec):
            ww=[wes[f'f76r.{row}.w{j+k}'] for k in range(mode+1)]
            assert all(w[3]==w[4] for w in ww)
            txt=' '.join(w[3] for w in ww)
            assert txt==[forms,['chedy ol','chedy qol','shedy ol','shedy qol']][mode][i]
            out.append(dict(mode=mode,row=row,j=j,txt=txt,count=cnt['f76r'][txt] if not mode else 0,
                    x=ww[0][2][0],r=ww[-1][2][2],top=min(w[2][1] for w in ww),bottom=max(w[2][3] for w in ww)))
    save('view.tsv',out)
    template=(B/'view.template').read_text()
    html=template.replace('%%WORDS%%',json.dumps(out)).replace('%%JPG%%',encode(img)).replace('%%TEST%%',encode((B/'ink/compare.png').read_bytes()))
    with (OUT/'cards.tsv').open() as f:
        html=html.replace('%%CARDS%%',json.dumps([r for r in csv.DictReader(f,delimiter='\t') if int(r['delta'])],ensure_ascii=False))
    (B/'pen.html').write_text(html,encoding='utf-8')
if __name__=='__main__':build()
