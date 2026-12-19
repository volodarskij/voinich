"""Read the material around the selected cribs and test the frozen portions of the keys."""
from pathlib import Path
import sys,itertools,unicodedata,re,html
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
B=Path(__file__).parent
def read_key(k):return dict(zip(ABC,k))
def render(q,key):return ''.join(key[x] for x in q).replace('.','')
def simple_distance(query,text,allow_missing=False):
    # query is the fixed plaintext, text contains unknown signs '?'. End is free in the text.
    prev=list(range(len(query)+1))
    best=(prev[-1],0)
    for i,c in enumerate(text,1):
        skip=0 if c=='?' and allow_missing else 1
        col=[prev[0]+skip]
        for j,t in enumerate(query,1):
            col.append(min(prev[j]+skip,col[j-1]+1,prev[j-1]+(t!=c and c!='?')))
        best=min(best,(col[-1],i))
        prev=col
    return best
def distance_stream(q,s):
    # Semi-global edit distance of plaintext q to *any* substring of s.
    m=len(q);top=1<<(m-1);mask=(1<<m)-1
    eq=defaultdict(int)
    for i,c in enumerate(q):eq[c]|=1<<i
    eq['?']=mask
    pos=mask;neg=0;score=m
    for ch in s:
        w=eq[ch];v=w|neg
        h=(((w&pos)+pos)^pos)|w
        a=neg|~(h|pos);b=pos&h
        score+=int(bool(a&top))-int(bool(b&top))
        a<<=1;b<<=1
        pos=(b|~(v|a))&mask;neg=a&v
        yield score
def brute(q,s):
    prev=list(range(len(q)+1))
    for ch in s:
        col=[0]
        for j,c in enumerate(q,1):
            col.append(min(col[-1]+1,prev[j]+1,prev[j-1]+(ch not in ('?',c))))
        prev=col
        yield col[-1]
def check():
    rng=random.Random(63278)
    for _ in range(120):
        q=''.join(rng.choices('xyz',k=rng.randint(1,48)))
        s=''.join(rng.choices('xyz?',k=rng.randint(10,110)))
        assert list(brute(q,s))==list(distance_stream(q,s)),(q,s)
    for _ in range(500):
        q=''.join(rng.choices('ab',k=rng.randint(1,10)))
        s=''.join(rng.choices('ab?',k=rng.randint(1,15)))
        variants=(''.join(v) for v in itertools.product(*[('',c) if c=='?' else (c,) for c in s]))
        assert simple_distance(q,s,True)[0]==min(simple_distance(q,v)[0] for v in variants)
    print('120 distance checks and 500 optional deletion checks')
def verses():
    raw=(A/'plain62/source/Apocalypsis.html').read_text()
    x=raw.split('id="mw-content-text"')[1].split('<!--')[0]
    chapters=re.split('<h2 id="Caput_([0-9]+)">',x)
    found={}
    for book,raw in zip(chapters[1::2],chapters[2::2]):
        pars=re.findall('<p(?: [^>]*)?>(.*?)</p>',raw,re.S)
        tokens=re.split('<sup>([0-9]+)</sup>',' '.join(pars))
        for v,s in zip(tokens[1::2],tokens[2::2]):
            t=simple(html.unescape(re.sub('<[^>]+>',' ',s))).replace('v','u').replace('j','i')
            assert book+'.'+v not in found
            found[book+'.'+v]=t
    assert 'sanctussanctussanctusdominus' in found['4.8']
    return found
def concordance(queries,book,keystr):
    """No deletions for the fixed Sanctus and German keys."""
    k=read_key(keystr);assert '.' not in keystr
    trie={}
    for v,t in book.items():
        new={};node=trie
        for c in t[:38]:
            val=c if c in keystr else new.setdefault(c,len(new))
            node=node.setdefault(val,{})
            node.setdefault('*',[]).append(v)
    best={v:(0,'','','','') for v in book}
    for page,off,q,loc in queries:
        for d in (-1,1):
            s=q[::d];p=loc[::d];letters=render(s,k)
            for i,ch in enumerate(letters):
                node=trie;new={}
                for j in range(i,min(i+38,len(s))):
                    z=letters[j];symbol=z if z!='?' else new.setdefault(s[j],len(new))
                    node=node.get(symbol)
                    if node is None:break
                    if '*' in node:
                        for v in node.pop('*'):
                            if best[v][0]<j-i+1:best[v]=(j-i+1,p[i],d,s[i:j+1],letters[i:j+1])
    return best
def get_xref(v):
    data=list(segments(v))
    rows=read_tsv(OUT/f'{v}_hits.tsv')
    books=(ROOT/'corpus/book.txt').read_text().splitlines();lib={r['source']:t for r,t in zip(read_tsv(OUT/'catalog.tsv'),books)}
    specs=[('sanctus','west.Apocalypsis',7846,24),('wo7first','recipe.wo7',172077,19),
           ('wo7second','recipe.wo7',173437,19),('neh','heb.NEH',16923,25),('psalm','west.Liber_Psalmorum',19746,19)]
    lines=[];context=[];transfer=[];checks=[];verses_out=[];resume=[];passages=[];allpages=pages(v)
    for label,book,pos,expected in specs:
        items=[r for r in rows if r['book']==book and int(r['offset'])==pos and int(r['length'])==expected]
        assert items,label
        for case in items:
            keystr=case['key'];key=read_key(keystr)
            if label.startswith('wo7') and keystr!='twvrunz???dlge?????':continue
            entry=case['entry'];p=case['page'];d=int(case['dir'])
            pg,o,s,loc=next(a for a in data if a[0]==p and entry in a[-1])
            ls=loc[::d];raw=s[::d];i=ls.index(entry);end=ls.index(case['end'])+1
            q=raw[i:end];t=lib[book][pos:pos+expected]
            assert q==case['raw'] and render(q,key)==t
            for sign in (-1,1):
                dest=pos+expected if sign==1 else pos
                target=lib[book][dest:dest+24] if sign==1 else lib[book][max(0,dest-24):dest][::-1]
                extra=raw[end:] if sign==1 else raw[:i][::-1]
                actual=render(extra,key)
                # Optional blanks can change the optimal alignment for keys with nulls.
                err,size=simple_distance(target,actual,allow_missing='.' in keystr)
                context.append([v,label,p,keystr,sign,case['entry'],q,t,len(target),target,actual[:len(target)],err,size,extra[:35]])
            line_no=int(entry.split('.')[1].split(':')[0])
            for rr,w in allpages[p]:
                if abs(rr.line-line_no)>1:continue
                words=w[::d]
                text=[''.join(key[x] for x in word[::d]).replace('.','') if word else '|' for word in words]
                lines.append([v,label,keystr,rr.name,d,' '.join(words),' '.join(text)])
            # Record all non-conflicting seed mappings on a different leaf of the same family.
            if label not in ('sanctus','wo7first','neh'):continue
            same=0
            for other in rows:
                if case['book'].split('.')[0]!=other['book'].split('.')[0] or other['dir']!=case['dir']:continue
                if re.match(r'^f\d+',other['page'])[0]==re.match(r'^f\d+',p)[0]:continue
                if label!='neh' and int(other['seed_nulls']):continue
                q_key=read_key(other['key'])
                # Check the first 19 kept letters directly, so unknowns after them cannot constrain a key.
                new=key.copy();count=0
                for c in other['raw']:
                    value=q_key[c]
                    if new[c]=='?':
                        if value!='.' and value in new.values():break
                        new[c]=value
                    elif new[c]!=value:break
                    count+=value!='.'
                    if count==19:
                        same+=1
                        transfer.append([v,label,keystr,other['entry'],other['book'],other['offset'],other['read'][:19]])
                        break
            checks.append([v,label,keystr,case['entry'],case['end'],same])
            if label=='neh':continue
            passage=lib[book][pos+expected:pos+expected+24]
            family={'sequel':passage}
            if label=='sanctus':
                family.update({'mass':'inusdeussabaothplenisunt','lord': 'dominusdeusomnipotens','deus':'deusomnipotensquierat'})
                allverses=verses()
                found=concordance([a for a in data if a[0]!='f108r'],allverses,keystr)
                for ident,z in found.items():verses_out.append([v,ident,allverses[ident][:38],*z])
            elif label=='wo7first':
                family.update({'geuss':'geussanndiehuenner','hen':'anndiehuenner','spice':'saltzvndgewurtz','spice2':'salltzvnndgewurtz'})
            passing=concordance(data,family,keystr)
            for ident,z in passing.items():
                target=family[ident]
                approx=(len(target),'',0,'')
                for paper,off,seq,address in data:
                    for side in (-1,1):
                        text=render(seq[::side],key)
                        values=list(distance_stream(target,text))
                        n=min(values)
                        if n<approx[0]:
                            j=values.index(n)
                            err,used=simple_distance(target[::-1],text[:j+1][::-1][:len(target)*2])
                            assert err==n
                            approx=(n,address[::side][j-used+1],side,text[j-used+1:j+1])
                resume.append([v,label,ident,target,*z,*approx])
    return context,lines,checks,transfer,verses_out,resume
def main():
    check()
    names=['context','lines','check','relatives','verses','sequel']
    cols=['version label page key side entry ms decoded len expected projected optimistic_edits used raw',
          'version label key line order words reading',
          'version label key start end different_19',
          'version label key start book offset message19',
          'version verse target matched start direction ms assigned',
          'version label request target matched start direction ms assigned optimistic_edits near_start near_direction near_text']
    values=[get_xref(v) for v in ('ZL','IT')]
    for j in range(len(cols)):
        rows=values[0][j]+values[1][j]
        tsv('anchor_'+names[j]+'.tsv',cols[j],rows)
if __name__=='__main__':main()
