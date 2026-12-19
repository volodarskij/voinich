from source import *
orig=['f29r.6','f40r.1','f87v.2','f1v.3','f36v.3']
if __name__=='__main__':
 pairs=[]
 for name in orig:
  p,l=name.split('.')
  f=fol(p)
  boxes=[v[2]for v in f['words'] if v[2] and v[0].split('.w')[0] in [name,p+'.'+str(int(l)+1)]]
  top=min(b[1] for b in boxes)-55;bottom=max(b[3]for b in boxes)+50
  pairs.append(('cross/'+name,url(p,f'0,{max(0,top)},{f["width"]},{bottom-max(0,top)}','1540,')))
 fetch(pairs,'cross/image.tsv')
