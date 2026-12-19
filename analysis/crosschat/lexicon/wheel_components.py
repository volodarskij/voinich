from lex import *
from PIL import Image
from scipy.ndimage import label,find_objects
A=np.asarray(Image.open(D.parents[1]/'stage32/column/ring.jpg').convert('L'))
centers=[(715,279),(1290,623),(938,1162),(424,888)]
if __name__=='__main__':
    for x,y in centers:
        crop=A[y-75:y+75,x-75:x+75]
        L,n=label(crop<150,np.ones((3,3)))
        print(x,y)
        for j,(a,b) in enumerate(find_objects(L)):
            count=(L[a,b]==j+1).sum()
            if count>25:print(x+b.start-75,y+a.start-75,x+b.stop-75,y+a.stop-75,count)
