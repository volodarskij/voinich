from get import *
def vote(r,i):
 def mask(w):return re.sub('[kt]','*',w)
 def side(s):
  for j in range(i+s,i+4*s,s):
   if 0<=j<len(r.words) and valid(r.words[j]):
    w=r.words[j]
    if mask(r.words[i])==mask(w):return 0,'='+w
    return (1 if 't' in w else -1),w
  return 0,'-'
 left,wl=side(-1);right,wr=side(1);v=left+right
 return 't' if v>0 else 'k' if v<0 else '-',wl,wr
def main():
 rows={r.name:r for r in read('ZL',True)}
 with (D/'votes.tsv').open('w') as f:
  print('id','row','first','second','left','right','vote',sep='\t',file=f)
  for z in json.loads((D/'key.json').read_text()):
   r=rows[z['row']];i=z['position'];assert z['word']==r.words[i]
   a,b,c=vote(r,i)
   print(z['id'],r.name,z['word'],z['alt'],b,c,a,sep='\t',file=f)
if __name__=='__main__':main()
