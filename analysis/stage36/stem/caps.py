"""Exploratory annotation of extent of the upper p arm relative to the next glyph."""
import measure as m
from source import B,read,fol,fetch,url,write,load
from collections import defaultdict
import sys
D=m.D

def candidates():
    seen={}
    for filename in ['examples.tsv','extended_links.tsv']:
        for t in load(D/filename):
            seen[t['file']]=t['url']
    ref={(t['id'],int(t['position'])) for t in load(D/'measure.tsv')if t['kind']=='innerP'}
    for p in m.pages:
        f=fol(p)
        g=defaultdict(list)
        for it in f['glyphs']:g[it[0]].append(it)
        rows={r.name:r for r in m.corpus if r.p==p and r.kind=='P0'}
        for i,w in enumerate(f['words']):
            name,idx=w[0].rsplit('.w',1)
            if name not in rows:continue
            row=rows[name]
            k=int(idx)-1
            if not (0<=k<len(row.words) and row.words[k] and w[3]==row.words[k]==''.join(t[1] for t in g[i])):continue
            for j,t in enumerate(g[i]):
                if not j:continue
                l=g[i][j-1]
                if l[1]!='p' or not(l[2] and t[2]):continue
                if row.start and k==0 and j==1:kind='pilot' if w[0] in m.PILOTS else 'leadP'
                elif (w[0],j+1) in ref:kind='innerP'
                elif j>=2 and t[1] in ('ch','sh','o'):kind='moreInner'
                else:continue
                file='stem/examples/'+w[0]+'-'+str(j+1)+'.jpg'
                if file in seen:link=seen[file]
                else:
                    x=max(0,min(l[2][0]-45,t[2][0]-115)); y=max(0,l[2][1]-30)
                    width=min(t[2][0]+155,f['width'])-x; h=min(t[2][-1]+50,f['height'])-y
                    link=url(p,f'{x},{y},{width},{h}')
                origin=int(link.split('/')[-4].split(',')[0])
                yield dict(id=w[0],ZL=w[3],paragraph=int(row.start),kind=kind,glyph=t[1],x=t[2][0]-origin,file=file,url=link)
if __name__=='__main__':
    data=list(candidates())
    if '--get' in sys.argv:
        fetch([(d['file'][:-4],d['url'])for d in data],'stem/cap_links.tsv')
    if '--score' in sys.argv:
        manual={k:(int(v),int(x))for k,v,x in (line.split() for line in (D/'tips.txt').read_text().splitlines())}
        for d in data:
            d['tip'],d['body']=manual[m.Path(d['file']).stem]
            d['visual']=d['tip']-d['body']
            d['beyond']=d['tip']-d['x']
        assert len(data)==len(manual)
    write(D/'caps.tsv',data)
