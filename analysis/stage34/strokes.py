from align import *
# Locations marked by free reader, one additional positive control on the same side.
samples=[('first_bridge',2818,1094,1108),('second_bridge',2843,1097,1107),('ch',1793,1710,1726)]
def main():
 d={(int(t['b']),t['box']):(int(t['x']),int(t['y'])) for t in load(B/'pilot/align.tsv') if t['p']=='17r'}
 out=[]
 for label,x,u,v in samples:
  for b in bands:
   dx,dy=d[b,'A'] if label!='ch' else ((1,0) if b==15 else (2,1))
   for w in [1,2,3]:
    m=band('17r',b,(x-10,u-10,x+12,v+12))
    def probe(r,s,y):
     i=10+dy+y-u+s;j=10+dx+r
     return m[i-w:i+w+1,j-w:j+w+1].mean()
    top=probe(0,0,u);bottom=probe(0,0,v)
    lower=sum(probe(r,s,u)>probe(r,s,v) for r in range(-2,3) for s in range(-2,3))
    out.append(dict(site=label,b=b,width=2*w+1,dx=dx,dy=dy,hi=round(top,2),lo=round(bottom,2),darker_below=lower))
 write(B/'optical/bridges.tsv',out)
if __name__=='__main__':main()
