"""One k and one t are missing from identical frames on the same panel."""
import re,sys
def eligible(w):
 return w.count('k')+w.count('t')==1 and not re.search('p|f|c[kt]h',w)
def work(line):
 a=line.split()
 i,=[j for j,w in enumerate(a) if '*' in w]
 f=a[i]
 assert f.count('*')==1 and eligible(f.replace('*','k'))
 def side(s):
  for j in range(i+s,i+4*s,s):
   if 0<=j<len(a) and eligible(a[j]):
    if re.sub('[kt]','*',a[j])==f:return 0
    return 1 if 't' in a[j] else -1
  return 0
 return f,side(-1)+side(1)
def restore(line1,line2):
 f,u=work(line1);g,v=work(line2);assert f==g
 if u==v:return u,v,'?','?'
 return u,v,f.replace('*','t' if u>v else 'k'),g.replace('*','k' if u>v else 't')
if __name__=='__main__':print(*restore(*sys.argv[1:]))
