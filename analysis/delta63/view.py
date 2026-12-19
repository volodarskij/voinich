"""Bind selected matches to exact ZL letter addresses and record scan geometry."""
from core import *
import zipfile
HEB='אבגדהוזחטיכלמנסעפצקרשת'
MAPPING=dict(zip('abcdefghijklmnopqrstuv',HEB))
def toheb(s):return ''.join(MAPPING.get(c,c) for c in s)
def geom(pg,line,word):
    j=next(j for j,w in enumerate(pg['words']) if w[0]==f'{line}.w{word}')
    item=pg['words'][j]
    glyphs=[(x[1],x[2],x[3]) for x in pg['glyphs'] if x[0]==j]
    assert ''.join(g[0] for g in glyphs)==item[3],(line,word,item[3],glyphs)
    return item[3], [box for name,box,tier in glyphs for c in name]
def setup():
    cases=[]
    data=list(segments())
    book=dict(zip([r['source'] for r in read_tsv(OUT/'catalog.tsv')],(ROOT/'corpus/book.txt').read_text().splitlines()))
    hits=read_tsv(OUT/'ZL_hits.tsv')
    spec=[('wo7first','f80r.30:4.1','recipe.wo7',172077,19),
          ('wo7second','f106r.25:5.1','recipe.wo7',173437,19),
          ('sanctus','f108r.49:5.4','west.Apocalypsis',7846,24),
          ('sanctus2','f77r.42:5.4','west.Apocalypsis',7846,21),
          ('neh','f115r.20:2.6','heb.NEH',16923,25),
          ('psalm','f114v.14:4.3','west.Liber_Psalmorum',19746,19)]
    with zipfile.ZipFile(A/'stage30/refs/explorer.zip') as archive:
        for name,entry,src,offset,n in spec:
            p=entry.split('.')[0]
            m=[r for r in hits if r['entry']==entry and r['book']==src and int(r['offset'])==offset and int(r['length'])>=n]
            if name.startswith('wo7'):m=[r for r in m if r['key']=='twvrunz???dlge?????']
            assert m
            keys=[r['key'] for r in m]
            if name=='sanctus2':keys=cases[-1]['keys']
            before=book[src][offset-5:offset]
            expected=book[src][offset:offset+n+24]
            pg=json.loads(archive.read('data/v1/folio/'+p+'.json'))
            side,o,s,loc=next(a for a in data if a[0]==p and entry in a[-1])
            direction=int(m[0]['dir']);s=s[::direction];loc=loc[::direction]
            i=loc.index(entry)
            indexes=[i];basemap=dict(zip(ABC,keys[0]))
            for k in keys:
                j=i;decoded='';change=dict(zip(ABC,k))
                while len(decoded)<n+1:
                    if change[s[j]]!='.':decoded+=change[s[j]]
                    j+=1
                indexes.append(j-1)
                assert decoded[:n]==expected[:n] and decoded[-1]!=expected[n],(name,k,decoded,expected)
                if decoded[-1]=='?':assert expected[n] in k
            assert len(set(indexes[1:]))==1
            j=indexes[-1]
            first=loc[i].rsplit('.',1)[0];last=loc[j].rsplit('.',1)[0]
            while i>0 and loc[i-1].rsplit('.',1)[0]==first:i-=1
            while j+1<len(s) and loc[j+1].rsplit('.',1)[0]==last:j+=1
            runs=[];pieces=[]
            for w,g in itertools.groupby(range(i,j+1),lambda i:loc[i].rsplit('.',1)[0]):
                where,num=w.split(':');cs=list(g)
                text,boxes=geom(pg,where,int(num))
                assert text==''.join(s[t] for t in cs[::direction]),(name,text,cs)
                if not runs or runs[-1]['line']!=where:runs.append({'line':where,'boxes':[]})
                codes=[]
                for t in cs:
                    tag=('first' if t==indexes[0] else 'end' if t==indexes[1] else 'keep' if indexes[0]<t<indexes[1] else 'extra')
                    box=boxes[int(loc[t].split('.')[-1])-1]
                    runs[-1]['boxes'].append([tag,box,t])
                    codes.append([tag,s[t],t])
                pieces.append((w,codes))
            for r in runs:
                active=[box for tag,box,t in r['boxes']]
                x0=min(b[0] for b in active);x1=max(b[2] for b in active)
                y0=min(b[1] for b in active);y1=max(b[3] for b in active)
                width=max(660,x1-x0+160)
                left=max(0,min(pg['width']-width,(x0+x1-width)//2))
                r['view']=[left,y0-45,width,y1-y0+94]
            cases.append(dict(id=name,page=p,entry=entry,n=n,keys=keys,dir=direction,before=before,ref=expected,
                tail=s[indexes[0]:indexes[1]+64],runs=runs,pieces=pieces,width=pg['width'],height=pg['height']))
            print(name,len(keys),n,entry,loc[indexes[1]],s[indexes[1]],expected[n])
    assert len(cases[4]['keys'])==3 and len(cases[5]['keys'])==8
    return cases
if __name__=='__main__':
    cases=setup()
    d=dict(abc=ABC,heb=HEB,items=cases,corpus={v:{p:[[r.name,' '.join(x or '|' for x in ws)] for r,ws in rows] for p,rows in pages(v).items()} for v in ('ZL','IT')})
    t=ROOT/'view.template'
    if t.exists():
        (ROOT/'read.html').write_text(t.read_text().replace('/*STYLE*/',(ROOT/'chant/page.template').read_text().split('<style>')[1].split('</style>')[0]).replace('/*PAYLOAD*/',json.dumps(d,ensure_ascii=False,separators=(',',':'))))
