from layout import *
def download():
 pairs=[]
 for key,p,x,y,w,h in [('left76','f76v',135,660,460,295),('left80','f80v',170,475,480,250),('right80','f80v',705,452,337,290),('first83','f83v',115,52,420,290),('top83','f83v',100,44,890,309)]:
  factor=fol(p)['width']/1050
  b=','.join(str(round(v*factor))for v in [x,y,w,h])
  pairs.append(('event/'+key,url(p,b,'1200,' if w>800 else 'full')))
 for p in ['f30v','f58v']:pairs.append(('event/'+p,url(p,w='950,')))
 for p,n in [('f76v',25),('f80v',19),('f83v',4),('f30v',10),('f58v',19)]:
  field=[x for x in fol(p)['words']if x[0].startswith(f'{p}.{n}.') and x[3]in ('psheoldy','sheoldy')]
  print(p,n,field)
  if field and field[0][2]:
   x,y,k,j=field[0][2];pairs.append(('event/'+p+'-word',url(p,f'{x-65},{y-25},{k-x+130},{j-y+50}')))
 fetch(pairs,'event/links.tsv')
if __name__=='__main__':download()
