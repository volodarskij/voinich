from fetch import *
def candidates():
 r={s:{l:ws for l,k,ws in read_ivtff(path)}for s,path in sources.items()}
 for d in each():
  if not outside(d['folio']):continue
  by=collections.defaultdict(list)
  for w in d['words']:by[w[0].split('.w')[0]].append(w)
  glyphs=collections.defaultdict(list)
  for g in d['glyphs']:glyphs[d['words'][g[0]][0]].append(g)
  for l,words in by.items():
   zl=r['ZL'].get(l,[])
   rf=r['RF'].get(l,[])
   it=r['IT'].get(l,[])
   if len(zl)!=len(words):
    assert '@' not in ''.join(zl)
    continue
   for j,w in enumerate(words):
    raw=zl[j];cod=rf[j] if len(rf)==len(zl) else '';tk=it[j] if len(it)==len(zl) else ''
    kinds=[]
    if '@' in raw:kinds.append('rare')
    if re.fullmatch('@[0-9]+;',cod):kinds.append('RF_single')
    if '?' in (tk,cod,w[3],w[4],w[5]):kinds.append('uncertain_single')
    if 'r' in (w[3],w[4],w[5]):kinds.append('r')
    if 'c' in (w[3],w[4],w[5]):kinds.append('c')
    unk=[g[2] for g in glyphs[w[0]] if g[1]=='?' and g[2]]
    if '?' in w[3] and '@' not in raw:kinds.append('uncertain')
    if not kinds:continue
    box=w[2]
    selected=False
    url='';center=''
    if box:
     if len(unk)==1:target=unk[0]
     else:target=box
     x=(target[0]+target[2])//2;y=(target[1]+target[3])//2
     x0=max(0,x-max(64,min(185,(box[2]-box[0])//2+34)))
     x1=min(d['width'],2*x-x0);y0=max(0,y-57);y1=min(d['height'],y+57)
     url=d['service']+f'/{x0},{y0},{x1-x0},{y1-y0}/full/0/default.jpg'
     center=f'{x-x0},{y-y0}'
     selected=any(k in kinds for k in ['rare','RF_single','c','uncertain_single']) or 'r' in kinds or 'uncertain' in kinds
    yield [w[0],raw,cod,tk,w[3],w[4],w[5],','.join(kinds),','.join(w[7]),center,len(unk),int(bool(selected)),url]
if __name__=='__main__':
 rows=list(candidates());save('targets.tsv',rows,'id ZL RF_if_equal IT_if_equal ZLexp ITexp RFexp group tier center n_q_box selected url')
 print(collections.Counter((r[7],bool(r[-1]),r[-2])for r in rows))
 print(sum(r[-2] for r in rows))
 if '--fetch' in __import__('sys').argv:retrieve('download',[(r[0],r[-1])for r in rows if r[-2]])
