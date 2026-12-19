from measure import *
def verify():
 raw=list(csv.DictReader(open('measurements.tsv'),delimiter='\t'))
 table={r['id']:r for r in raw}
 cmp=0
 for path in sorted(Path('scans').glob('*.json')):
  for img,inf in rows(path.stem):
   row=table[inf['id']]
   I=normimg(img,inf['x'],inf['base'],inf['xheight'])
   x,b=24+int(row['dx']),72+int(row['dy'])
   L=I[b-62:b+10,x-13:x+41]
   for t in [25,35,45]:
    _,labels,stats,xy=cv2.connectedComponentsWithStats((L<t/100).astype('uint8'),connectivity=4)
    areas=[size for (i,j,w,h,size),(cx,cy) in zip(stats[1:],xy[1:]) if i>0 and j>0 and i+w<L.shape[1] and j+h<L.shape[0] and cy<38 and 10<=cx<45 and size>=15]
    assert abs(max(areas+[0])/576-float(row['loop'+str(t)]))<.000006, (inf['id'],t)
    cmp+=1
 assert cmp==3*len(raw)
 print('Independent checks passed',cmp)
if __name__=='__main__':verify()
