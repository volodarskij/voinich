from geometry import *
# Approximate ranges of dark terminal bars by arc. Overlap retained.
raw=[
[(10,43,3),(198,265,3),(423,470,3),(628,685,3)],
[(65,113,3),(265,324,4),(454,515,4),(679,709,0)],
[(108,164,4),(335,388,4),(540,612,4)],
[(175,242,4),(379,428,4),(570,631,4)],
[(0,57,4),(205,254,3),(395,438,0),(630,680,3)],
[(87,125,3),(298,344,3),(492,530,2)],
[(108,136,2),(265,314,3),(469,545,4),(667,708,1)],
[(116,170,4),(314,372,4),(518,580,4)],
[(0,20,1),(168,207,3),(389,427,3),(554,598,3)],
[(0,32,2),(195,228,3),(335,374,3),(483,514,3),(648,680,3)],
[(65,109,3),(233,270,3),(400,434,3),(554,604,3)],
[(0,32,2),(155,203,3),(320,360,3),(506,544,0),(671,707,1)],
[(74,121,3),(237,281,0)],
[],
[(178,221,3),(360,400,2),(523,561,2)],
[(137,195,3),(344,393,3),(524,572,3)],
[(149,204,4),(349,403,4),(547,594,3)]]
def conv(k,col,row=86):
    r=rows('windows')[k-1]
    x,y,a,z=[float(r[f]) for f in ('x','y','angle','zoom')]
    dx=(col-355)/z;dy=(row-95)/z
    c=np.cos(np.deg2rad(a));s=np.sin(np.deg2rad(a))
    return (x+dx*c+dy*s,y+dy*c-dx*s)
def run():
    data=[]
    for i,coords in enumerate(raw,1):
        for x,y,n in coords:
            t,r=degrees(*conv(i,(x+y)/2))
            u,w=degrees(*conv(i,x));v,h=degrees(*conv(i,y))
            data.append([i,x,y,n,t,r,u,v])
    table('raw','window left right tentative angle distance first last',data)
    for k in range(1,18):
        print(k,' '.join('%.2f/%d'%(r[4],r[3]) for r in data if r[0]==k))
if __name__=='__main__':run()
