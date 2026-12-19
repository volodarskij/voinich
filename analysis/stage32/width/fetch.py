from choose import *
import subprocess,concurrent.futures,random
def assignment():
 a=select(('page',));b=select()
 write(D/'matches.tsv',[dict(series=tag,pair=j+1,gap=k,dot=m) for tag,L in [('same',a),('broad',b)] for j,(k,m) in enumerate(L)])
 ids=sorted({w for u in a+b for w in u})
 rng=random.Random(323123);rng.shuffle(ids)
 cards=[]
 for j,w in enumerate(ids,1):
  r=indexes[w];d=fol(r['page']);x=r['x0']+1;y=round(r['y']-3.3*r['h']);l=r['x1']-x-1;h=round(5.5*r['h'])
  assert x>=0 and y>=0 and l>0 and x+l<=d['width'] and y+h<=d['height']
  cards.append(dict(card=f'G{j:03}',site=w,url=d['service']+f'/{x},{y},{l},{h}/full/0/default.jpg'))
 write(D/'lookup.tsv',cards)
 return cards
def get(r):
 dst=D/'cards'/(r['card']+'.jpg')
 if dst.exists() and dst.read_bytes().startswith(b'\xff\xd8'):return
 subprocess.run(['curl','-fsSL','--max-time','35','--retry','3',r['url'],'-o',str(dst)],check=True)
if __name__=='__main__':
 cards=assignment();print(len(cards),flush=True);(D/'cards').mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(get,cards))
