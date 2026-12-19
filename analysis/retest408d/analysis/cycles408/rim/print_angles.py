from geometry import *
def rec(angles,r=1173,zoom=2):
 for t in angles:
  x,y=polar(t,r)
  yield [t,194,int(round(x)),int(round(y)),-t,zoom]
import json
if __name__=='__main__':print(json.dumps(list(rec(range(233,307,12)))))
