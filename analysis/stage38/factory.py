from predict import *
import string
U=B/'blind'
def trial():
 rng=random.Random(384425)
 groups={t['p']:t['sheet']for t in items+load(T/'key.tsv')}
 hand={t['p']:t['id']for t in load(T/'key.tsv')}
 hidden={t['id']:t['heads']for t in load(T/'outside/labels.tsv')}
 obs={t['p']:int(int(labelsets[0][t['id']]['heads'])==2)for t in items if labelsets[0][t['id']]['heads']!='?'}
 source=defaultdict(list)
 for r in read():
  if r.kind.startswith('P')and r.p in groups:source[r.p].append([s or '?'for s in r.words])
 df=Counter(w for rows in source.values()for w in set(sum(rows,[])))
 words=sorted(k for k in df if 3<=df[k]<=11 and 4<=len(k)<=6)
 stems=sorted(k for k in df if len(k)==3 and 3<=df[k]<=50 and k[-1]not in 'ym')
 modes=['token','form','sparse','space','noise']*10+['real'];rng.shuffle(modes)
 encrypted=[];keys=[]
 for b,mode in enumerate(modes,1):
  book=f'B{b:02}'
  plain=string.ascii_lowercase;table=str.maketrans(plain,''.join(rng.sample(plain,26)))
  q=sorted(set(groups.values()));rng.shuffle(q)
  gid={s:f'G{j:02}'for j,s in enumerate(q,1)}
  pages=list(obs)+additional;rng.shuffle(pages)
  code=rng.sample(stems if mode=='form'else words,2)
  for j,p in enumerate(pages,1):
   test=p in hand;tag=f'V{j:03}';rows=[r.copy()for r in source[p]]
   truth=obs[p]if not test else ('?'if hidden[hand[p]]=='?'else int(hidden[hand[p]]=='2'))
   y=truth if mode=='real'else int(rng.random()<.68)
   slot=mark=''
   if mode in ('token','form')or mode=='sparse'and rng.random()<.5:
    mark=code[y]+(rng.choice(['dy','ol','ar','aiin']) if mode=='form'else '')
    cells=[(l,i)for l,r in enumerate(rows)for i in range(1,len(r)-1)if r[i]!='?']
    if not cells:cells=[(l,i)for l,r in enumerate(rows)for i in range(len(r))if r[i]!='?']
    l,i=rng.choice(cells);slot=f'{l+1}.{i+1}';rows[l][i]=mark
   if mode=='space':
    rate=(.30 if y else .03)
    rows=[[w for i,w in enumerate(r)if i in (0,len(r)-1)or rng.random()>rate]for r in rows]
   text=' | '.join(' '.join(t.translate(table)for t in row)for row in rows)
   encrypted.append(dict(book=book,page=tag,group=gid[groups[p]],label='?'if test else y,text=text))
   keys.append(dict(book=book,page=tag,mode=mode,folio=p,test=int(test),bit=y,slot=slot,mark=mark,form=mark.translate(table),words=sum(map(len,rows)),lines=len(rows)))
 write(U/'hide/samples.tsv',encrypted);write(U/'key.tsv',keys)
if __name__=='__main__':trial()
