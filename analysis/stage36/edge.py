from flourish import *
D=B/'edge'
def run():
 rows=[r for r in read() if r.kind in ('P0','P1') and r.words[0].startswith('p')]
 it={r.name:r for r in read('IT')}
 info={};missing=[]
 for r in rows:
  p=r.p;f=fol(p)
  i=next((k for k,t in enumerate(f['words'])if t[0]==r.name+'.w1'),None)if f else None
  g=[a for a in f['glyphs'] if a[0]==i]if i is not None else []
  if len(g)<2 or not(g[0][2] and g[1][2]) or ''.join(t[1] for t in g)!=r.words[0]:
   if not r.start:missing.append(r.name)
   continue
  l,t=g[:2];x=t[2][0]-81;y=l[2][1]-22
  h=t[2][3]+32-y
  if h<60 or x<0 or y<0 or x+221>f['width'] or y+h>f['height']:
   if not r.start:missing.append(r.name)
   continue
  info[r.name]=dict(line=r.name,page=p,q=r.q,number=r.line,first=int(r.start),ZL=r.words[0],IT=it[r.name].words[0] if r.name in it else '',glyph=t[1],link=url(p,f'{x},{y},221,{h}'))
 selected=set();pairs=[]
 for k,r in info.items():
  if r['first']:continue
  selected.add(k)
  pool=[x for x in info.values() if x['first'] and x['glyph']==r['glyph'] and x['q']==r['q']]
  if pool:
   best=min(pool,key=lambda t:(t['page']!=r['page'],abs(t['number']-r['number']),t['line']))
   selected.add(best['line'])
   pairs.append(dict(case=k,control=best['line'],local=int(best['page']==r['page'])))
  for t in pool:
   if t['ZL']==r['ZL']:selected.add(t['line'])
 keys=sorted(selected);random.Random(36421).shuffle(keys)
 data=[dict(sample=f'B{i:03d}',**info[k])for i,k in enumerate(keys,1)]
 print(sorted(missing),len(data),len(pairs),flush=True)
 write(D/'key.tsv',data);write(D/'matches.tsv',pairs)
 fetch([('edge/in/'+r['sample'],r['link'])for r in data],'edge/links.tsv')
if __name__=='__main__':run()
