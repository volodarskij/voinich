"""Fixed-key transfer. With all eight subsets per three free characters and both states of the fourth."""
from pathlib import Path
import sys,itertools,csv,html,re,unicodedata
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from bank import old,write
ABC='oeaydiklrtnqshcpfmg'
KEY=dict(zip('phedkstan','deusmrpic'))
NULL='cfioqy'
FREE=sorted(set(ABC)-KEY.keys()-set(NULL))
assert len(FREE)==4
def verses():
    raw=(D.parent/'source/Liber_Psalmorum.html').read_text()
    x=raw.split('id="mw-content-text"')[1].split('<!--')[0]
    pars=re.findall('<p(?: [^>]*)?>(.*?)</p>',x,re.S)
    assert len(pars)==150
    for i,par in enumerate(pars,1):
        vv=re.split('<sup>([0-9]+)</sup>',par)
        for label,s in zip(vv[1::2],vv[2::2]):
            t=html.unescape(re.sub('<[^>]+>',' ',s)).lower()
            t=t.replace('æ','ae').replace('œ','oe').replace('v','u').replace('j','i')
            t=re.sub('[^a-z]','',unicodedata.normalize('NFKD',t))
            if t:yield str(i)+'.'+label,t
def segment(v):
    pages=old.book(v)
    for p,lines in pages.items():
        words,loc=old.stream(lines);raw='';address=[]
        for w,where in zip(words,loc):
            raw+=w or '|';address+=[where]*len(w or '|')
        for d in (1,-1):
            yield p,d,raw[::d],address[::d]
def trie(phrases):
    root={}
    for i,t in phrases.items():
        node=root;letters={}
        for c in t[:45]:
            if c in KEY.values():sym=c
            else:
                sym=letters.setdefault(c,str(len(letters)))
                if len(letters)>len(FREE):break
            node=node.setdefault(sym,{})
            node.setdefault('',[]).append(i)
    return root
def search(phrases,data):
    root=trie(phrases);best={};locs={};details={}
    # Each node lists all sources sharing the prefix. Update it once per search.
    for p,d,seq,address in data:
        for i in range(16):
            erase=NULL+''.join(a for j,a in enumerate(FREE) if i>>j&1)
            raw=seq.translate(str.maketrans('','',erase))
            positions=None
            decoded=raw.translate(str.maketrans({k:v for k,v in KEY.items()}|{c:c.upper() for c in FREE}))
            for start,sym in enumerate(decoded):
                unseen={}
                z='0' if 'A'<=sym<='Z' else sym
                if z not in root:continue
                if z=='0':unseen[sym]='0'
                node=root[z];j=start
                while node:
                    if '' in node:
                        for index in node.pop(''):
                            if best.get(index,0)>=j-start+1:continue
                            if positions is None:positions=[k for k,c in enumerate(seq) if c not in erase]
                            a=positions[start];b=positions[j]
                            best[index]=j-start+1
                            locs[index]=[p,d,address[a],address[b],erase,seq[a:b+1],decoded[start:j+1]]
                    j+=1
                    if j>=len(decoded):break
                    c=decoded[j]
                    if 'A'<=c<='Z':c=unseen.setdefault(c,str(len(unseen)))
                    node=node.get(c)
        if p=='probe':break
    return [(k,best.get(k,0),t[:45],*locs.get(k,['']*7)) for k,t in phrases.items()]
def main():
    book=dict(verses());s=book['21.2']
    assert s.startswith('deusdeusmeusrespiceinmequaremedereliquisti')
    extra={'next':s[19:],'omit_in':s[21:],'question':s[23:],'verse3':book['21.3']}
    trial=extra['next'][:22];rev={v:k for k,v in KEY.items()};letters=iter(FREE)
    injected=''
    for c in trial:
        if c not in rev:rev[c]=next(letters)
        injected+=rev[c]+'qc'
    assert search({'positive':trial},[('probe',1,injected,['T']*len(injected))])[0][1]==len(trial)
    results=[]
    print('Verse starts',len(book),'control',len(trial),flush=True)
    for v in ['ZL','IT']:
        seq=list(segment(v))
        for scope,phrases,parts in [
            ('rest',book,[r for r in seq if r[0]!='f114v']),
            ('full',extra|{'origin':s},seq)]:
            # At verse boundaries do not use letters of the following verse.
            found=search(phrases,parts)
            results.extend([(v,scope,*r) for r in found])
            print(v,scope,sorted(((r[1],r[0],r[3]) for r in found),reverse=True)[:5],flush=True)
    write('transfer.tsv',results,'edition scope verse matched goal page dir first last erase raw assigned')
    freeze=[]
    for r in old.iv.read('ZL'):
        if r.name not in ['f114v.14','f114v.15']:continue
        for i,w in enumerate(r.words,1):
            freeze.append((r.name,i,w,''.join(c for c in w if c not in NULL),''.join(KEY.get(c,'?') for c in w if c not in NULL)))
    write('fixed.tsv',freeze,'line i eva kept decoded')
if __name__=='__main__':main()
