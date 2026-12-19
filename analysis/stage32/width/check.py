from power import *
def val(w):
 return int(w[0] in 'sdy')-int(w[0] in 'qktfp')
def test(pairs,tag):
 print(tag,len(pairs))
 if not pairs:return
 def assess(score):
  z=np.array([[score(indexes[x]['right'])-score(indexes[y]['right']) for x,y in pairs]])
  lab=[indexes[x]['q'] for x,y in pairs]
  q,m=coherent(z,lab)
  return int(z.sum()), round(float(refperm(z,lab)[0]),6),' '.join(f'{a}={v}' for a,v in zip(q,m[0]))
 print('score',assess(val))
 for part in zip(*pairs):
  vals=[indexes[u]['right'] for u in part]
  print('mean width %.3f, px %.2f'%(np.mean([indexes[u]['width'] for u in part]),np.mean([indexes[u]['px'] for u in part])),'letters',sorted(Counter(w[0] for w in vals).items()),'qo',sum(w.startswith('qo') for w in vals),'value',sum(val(w) for w in vals))
 print('Y/d/s',assess(lambda w:int(w[0] in 'yds'))[:2],'lower-qo',assess(lambda w:-int(w.startswith('qo')))[:2],'lower-k/t',assess(lambda w:-int(w[0] in 'kt'))[:2])
def main():
 for scope in ('same','broad'):
  pairs=[(t['gap'],t['dot']) for t in load(D/'matches.tsv') if t['series']==scope]
  test(pairs,scope)
  test([(a,b) for a,b in pairs if all(indexes[i]['cutIT'] and indexes[i]['cutIT'][0]==indexes[i]['right'][0] for i in [a,b])],scope+'-IT')
  test([(a,b) for a,b in pairs if all(not indexes[i]['para'] for i in [a,b])],scope+'-inside')
  test([(a,b) for a,b in pairs if indexes[a]['width']<=indexes[b]['width']],scope+'-reverse-width')
  test([(a,b) for a,b in pairs if all(indexes[i]['ill']=='H' for i in [a,b])],scope+'-herbal')
if __name__=='__main__':main()
