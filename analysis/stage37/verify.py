from source import *
from locate import pages,rank
from statistics import mean,median
from PIL import Image
def rows(file,**kw):
 return [r for r in load(B/(file+'.tsv'))if all(r[k]==str(v)for k,v in kw.items())]
def one(file,**kw):
 r,=rows(file,**kw);return r
def main():
 pics=list(B.rglob('*.jpg'))
 for f in pics:
  with Image.open(f)as im:im.verify()
 g=rows('rivals/leaves',book='ZL',mode='free')
 p=pages()
 assert len(g)==58
 answers=[]
 for r in g:
  x=r['folio'];poss=[r['mate']]+r['rivals'].split(',')
  text=lambda f:p[f+'r']+p[f+'v']
  scores=rank(text(x),{w:text(w)for w in poss})
  top=[k for v,k in scores if v==scores[0][0]]
  answers.append((r['mate'] in top)/len(top))
  assert abs(float(r['top'])-answers[-1])<1.e-9
 assert sum(answers)==32
 for part,n,h in [('face',37,26),('extra',6,1)]:
  cond={'n':6}if part=='extra'else {'method':'six'}
  a=rows('fold/'+part,book='ZL',**cond)
  assert len(a)==n and sum(float(t['vote'])for t in a)==h
 g=rows('link/vote',part='control');assert len(g)==4 and all(t['rank1']==t['rank2']=='1'for t in g)
 assert len(rows('link/vote',part='test',rank1=1,rank2=1))==0
 assert [t['frag']for t in rows('link/chain',book='ZL',mode='both',alone=1)]==['212']
 for k,v in [('ordinary',.570132),('suffix',.501963)]:
  r=rows('cloze/pages',book='ZL',set=k)
  assert abs(mean(float(t['all'])for t in r)-v)<.000001
 for r in rows('cloze/strict_rows'):
  h=int(r['minimum'])
  assert int(r['n'])>=h and any(int(r[z])>=h for z in ('nk','nt'))
  if r['target']in ['ktlead','extend']:assert int(r['n'+r['obs'][0]])>=h
 assert one('cloze/strict',book='ZL',minimum=2,test='plain_vs_extend',method='all')['score']=='0.507271'
 assert one('witness/sensitivity',join=1,test='first',group='selected')['passing']=='85'
 assert one('echo/scan',text='ZL',test='tail',reversed=0)['at_least_3']=='0'
 assert one('echo/natural',text='ZL',group='same',length='all')['tail']=='563'
 assert one('glyph/gaps',id='f75v.47.w5')['px']=='28'
 assert one('glyph/gaps',id='f75v.47.w10')['px']=='8'
 a=rows('code/key');b=rows('code/reader/guesses');c=rows('code/hide/text')
 assert len(a)==len(b)==len(c)==1944
 hit=Counter();lengths=Counter()
 for t,r,z in zip(a,b,c,strict=True):
  assert (t['book'],t['item'])==(r['book'],r['item'])==(z['book'],z['item'])
  expected=min(('A','B'),key=lambda k:len(z[k].split()[0]))
  assert expected==t['add']
  if t['origin']!='?':hit[t['mode']]+=int(int(t['origin'])==int(r['target']!=expected))
  if t['mode']=='carry':lengths[t['book']]+=sum(len(z[k].replace(' ',''))for k in ('A','B','query'))
 assert hit=={'carry':374,'copy':377,'one':363,'twin':376} and median(lengths.values())==1967
 assert len(set(t['pos']for t in a if t['mode']=='real'))==24
 assert one('code/real',book='ZL',exclude=0,comparison='gain')['trials']=='31430'
 for t in rows('code/transfer'):
  if t['mode']=='same_marks_without_intent':continue
  r=rows('code/transfer_input',mode=t['mode'])
  assert int(t['items'])==len(r)
  if t['correct']:assert int(t['correct'])==sum(x['true']==x['pred']for x in r)
 print('OK',len(pics),'JPEG, 58 leaves, 1944 masked choices, transfers, controls and thresholds')
if __name__=='__main__':main()
