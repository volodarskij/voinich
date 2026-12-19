from traces import np
# x,y in a local display, centre, scale, clockwise rotation. Two arms tracked
# separately in the gap as their nature and continuity are both uncertain.
traces57={
'gap':(958,946,2.4,-303.7,(
  (269,91,272,151,270,205,256,268),
  (236,131,244,218,245,268,246,305))),
'arc':(1260,2252,2.4,-210.25,(
  (803-478,168,751-478,167,725-478,169,710-478,192,711-478,217,727-478,222,747-478,213),)),
'corner':(2510,3360,1.6,0,(
  (211,425-338,307,417-338,363,418-338,434,417-338),
  (209,450-338,209,490-338,224,531-338,262,506-338,299,464-338,315,515-338,293,562-338,247,579-338,175,582-338,85,556-338)))}
def points57(which):
    x,y,z,a,paths=traces57[which]
    v=np.deg2rad(a);m=np.array([[np.cos(v),-np.sin(v)],[np.sin(v),np.cos(v)]])
    points={}
    for i,coords in enumerate(paths,1):
        path=(np.array(coords).reshape(-1,2)-[239,169])/z @m +np.array([x,y])-.5
        for a,b in zip(path,path[1:]):
            n=max(2,int(2*np.linalg.norm(a-b)))
            for p in np.linspace(a,b,n).round().astype(int):
                points.setdefault((p[0],p[1]),i)
    return np.array([(*key,id) for key,id in points.items()])
def boxes57():
    return [(x-h,y-h,x+h,y+h) for k,(x,y,*_) in traces57.items() for h in [165 if k=='corner' else 102]]
