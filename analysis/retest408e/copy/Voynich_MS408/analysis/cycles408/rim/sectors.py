from lines import *
angles=[288,319,351,21,53,79,110,146,174,204,235,261,277,329,13,69,108,161,213,236]
def views():
    for i,t in enumerate(angles):
        x,y=polar(t,760 if i<12 else 275,sector_model(0))
        yield [i+1,194,round(x),round(y),-t,1 if i<12 else 1.44,800 if i<12 else 480,840 if i<12 else 235]
def project(i,u,v):
    _,_,x,y,a,z,w,h=list(views())[i-1]
    c=np.cos(np.deg2rad(a));s=np.sin(np.deg2rad(a))
    return x+(c*(u-w/2)+s*(v-h/2))/z,y+(c*(v-h/2)-s*(u-w/2))/z
def unproject(i,x,y):
    _,_,u,v,a,z,w,h=list(views())[i-1]
    c=np.cos(np.deg2rad(a));s=np.sin(np.deg2rad(a))
    return w/2+z*((x-u)*c-(y-v)*s),h/2+z*((x-u)*s+(y-v)*c)
if __name__=='__main__':table('sectors','id image x y angle zoom width height',list(views()))
