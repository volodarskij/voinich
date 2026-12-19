from registration import *
from trace57 import points57,traces57,boxes57
from shape import blobs,distances,summary
def locate():
    fitlog=[];rows=[];stats=[];records=[]
    verso,recto=photos('f57')
    v,r=field(verso),field(recto)
    for (name,(x,y,*_)),bounds in zip(traces57.items(),boxes57()):
        key='f57_'+name
        EXCLUDE[key]=boxes57();BOXES[key]=bounds
        beta,z=fit(v,r,key)
        data,stat=assess(v,r,key,beta)
        fitlog.extend(z);rows.extend(data);stats.extend(stat)
        px,py,st=points57(name).T
        rx,ry=warp_xy(px,py,beta)
        u,w=warp_xy(x,y,beta)
        rc=recto.shape[1]-1
        print(name,'projected centre',round(rc-u),round(w),'area',np.round([rc-rx.max(),rc-rx.min(),ry.min(),ry.max()]),flush=True)
        records.extend(zip([name]*len(px),st,px,py,rc-rx,ry))
    table('model57','page step inliers x y dx dy ux uy vx vy bx by u2x u2y uvx uvy v2x v2y',fitlog)
    table('held57','page x y radius ncc control_med control95 control_max ge dx dy local_best',rows)
    table('summary57','page radius N ncc control95 control_max ge controls positive',stats)
    table('measures57','name stroke x y recto_x recto_y',records)
if __name__=='__main__':locate()
