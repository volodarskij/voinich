"""Generate the page from recorded glyph coordinates. Validate the JS against Python."""
from cross import *
import zipfile
def model():
    z=zipfile.ZipFile(A/'stage30/refs/explorer.zip')
    pg=json.loads(z.read('data/v1/folio/f108r.json'))
    rows={}
    for row,words in pages('ZL')['f108r']:
        n=row.line
        if n<46 or n>49:continue
        groups=[]
        for i,w in enumerate(words):
            idx=next(j for j,word in enumerate(pg['words']) if word[0]==f'{row.name}.w{i+1}')
            items=[(c,box) for t,g,box,*_ in pg['glyphs'] if t==idx for c in g]
            assert ''.join(c for c,box in items)==w
            groups.append([[c,box,f'{n}.{i+1}.{k+1}'] for k,(c,box) in enumerate(items)])
        rows[n]=groups
    return {'rows':rows,'key':BASEKEY,'width':pg['width'],'height':pg['height'],
            'targets':{'mass':'sanctus sanctus sanctus dominus deus sabaoth pleni sunt caeli et terra',
                'book':'sanctus sanctus sanctus dominus deus omnipotens qui erat et qui est'}}
def validate(d):
    stats=read_tsv(B/'spacings.tsv')
    tests=[[r['merges'],r['channel'],int(r['correct']),r['output'][:37],r['got']] for r in stats if r['trim']=='suffix' and r['channel']!='paired4']
    test="""
    const code=require('./model.js'),[d,tests]=JSON.parse(require('fs').readFileSync(0,'utf-8'));
    for (const [mask,mode,n,text,got] of tests){
        const m=code.decode(d,mask,mode,'mass');
        if(m.conflict!==n||m.sequence.slice(0,37)!==text||m.sequence[n]!==got)throw Error([mask,mode,m.conflict,n,m.sequence.slice(0,37),text]);
    }
    for (const [r,n] of [['mass',34],['book',32]]){
        let t=code.decode(d,'101','paired',r,true);
        if(t.conflict!==n)throw Error(r);
    }
    console.log(tests.length+2,'independent interface checks');
    """
    subprocess.run(['node','-e',test],cwd=B,input=json.dumps([d,tests]),text=True,check=True)
if __name__=='__main__':
    d=model();validate(d)
    f=B/'page.template'
    if f.exists():
        (ROOT/'f108r.html').write_text(f.read_text().replace('/*MODEL*/',(B/'model.js').read_text()).replace('/*DATA*/',json.dumps(d,separators=(',',':'))))
