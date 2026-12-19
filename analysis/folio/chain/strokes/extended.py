from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from inside import units,read,write,defaultdict,Counter
from source import fol,load
import numpy as np

def code(r):
    if not r or r['clear']!='1':return '?'
    if r['form']=='ch':return '0' if r['states']=='000' else '?'
    if r['states'] not in ('111','222'):return '?'
    return '3' if r['loop']=='1' else r['states'][0]

def extract():
    scans={(r['page'],int(r['gi'])):r for r in load(D/'glyphs.tsv')}
    bypage=defaultdict(list)
    for r in read('ZL'):
        if r.kind=='P0':bypage[r.p].append(r)
    lines=[];samples=[];mapping=[];used=set()
    for page,rs in bypage.items():
        f=fol(page)
        glyph=defaultdict(list)
        if f:
            for gi,(i,c,*_) in enumerate(f['glyphs']):
                glyph[f['words'][i][0]].append((c,gi))
        for r in rs:
            words=[];sites=[]
            for j,w in enumerate(r.words):
                loc=r.name+'.w'+str(j+1)
                g=glyph[loc]
                valid=''.join(c for c,i in g)==w
                lookup={};offset=0
                if valid:
                    for c,gi in g:
                        lookup[offset]=(c,gi)
                        offset+=len(c)
                t=units(w)
                new=[];offset=0
                for pos,c in enumerate(t):
                    a,gi=lookup.get(offset,('',-1))
                    if a!=c:gi=-1
                    m=scans.get((page,gi))
                    if m:assert m['word']==loc and m['form']==c
                    label=code(m)
                    if c in ('ch','sh'):
                        if m:used.add((page,gi))
                        token='[C'+label+']' if label!='?' else '['+c+'?]'
                        mapping.append(dict(loc=loc,unit=pos+1,word=w,eva=c,token=token,gi=gi,states=m['states'] if m else '',reason='unmapped' if not m else 'uncertain' if label=='?' else 'ok'))
                    else:token=c
                    new.append(token)
                    if c in ('ch','sh','k','t'):
                        sites.append((j,pos,c,m,label,gi))
                    offset+=len(c)
                words.append(''.join(new) or '?')
            expanded=''.join(w+(r.cuts[i] if i<len(r.cuts) else '') for i,w in enumerate(words))
            lines.append(dict(line=r.name,quire=r.q,lang=r.lang,opening=int(r.start),raw=r.raw,extended=expanded))
            for z,(j,pos,c,m,label,gi) in enumerate(sites):
                if label not in ('1','2','3'):continue
                w=r.words[j];t=units(w)
                nxt=r.words[j+1] if j+1<len(words) and r.cuts[j]=='.' else ''
                s=dict(page=page,line=r.name,q=r.q,lang=r.lang,opening=int(r.start),initial=int(j==0),
                       loc=r.name+'.w'+str(j+1),gi=gi,unit=pos+1,word=w,prefix=''.join(t[:pos+1]),
                       label=int(label),joined=int(m['joined']),loop=int(m['loop']),agree=int(m['agree']),
                       sign=t[pos+1] if pos+1<len(t) else '$',next_word=nxt,
                       head=units(nxt)[0] if nxt else '',C='',K='',next_gi='')
                for j2,_,c2,_,tag,i2 in sites[z+1:]:
                    if not all(r.words[j:j2+1]) or any(b!='.' for b in r.cuts[j:j2]):break
                    kind='C' if c2 in ('ch','sh') else 'K'
                    if not s[kind]:
                        s[kind]=c2
                        if tag in ('1','2','3'):s['next_gi']=i2
                samples.append(s)
    for name,rows in [('extended-lines',lines),('extended-map',mapping),('extended-samples',samples)]:
        write(D/(name+'.tsv'),rows)
    print(len(lines),len(used),len(scans),Counter(r['token'] for r in mapping),len(samples),Counter(r['q'] for r in samples))
    return samples

if __name__=='__main__':extract()
