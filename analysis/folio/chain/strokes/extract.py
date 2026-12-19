import sys,ctypes
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent))
from layout_scan import path,fol,Image,np,read,write,defaultdict,Counter
lib=ctypes.CDLL('/tmp/voystroke.so')
lib.measure.argtypes=[ctypes.c_void_p,ctypes.c_double,ctypes.c_void_p]
lib.measure.restype=None

def run():
    lines={r.name:r for r in read('ZL') if r.kind=='P0'}
    rows=[];pics=[];skip=Counter()
    for page in sorted({r.p for r in lines.values()}):
        f=fol(page);file=path(page)
        if not file or not f:continue
        im=Image.open(file)
        if im.size!=(f['width'],f['height']):continue
        gray=im.convert('L')
        for gi,(i,c,box,t,conf,trust) in enumerate(f['glyphs']):
            if c not in ('ch','sh') or t!='T1' or not box:continue
            w=f['words'][i];loc,_,_,_,base=f['lines'][w[1]]
            if loc not in lines or not base or not base[4] or base[-1]:continue
            r=lines[loc];x,y,u,v=box;h=base[4];width=u-x
            if h<9 or not 1.15<=width/h<=4.2 or v<4*h or x<0 or u>im.width or v>im.height:continue
            # Find a horizontal bar from ink across the middle of the box.
            a=gray.crop((x,int(v-3.9*h),u,v)).resize((48,78),Image.Resampling.BILINEAR)
            z=np.asarray(a)
            lo,hi=np.percentile(z[-26:],[6,88])
            if hi-lo<24:continue
            coverage=(z[:,5:43]<(hi+lo)/2).mean(1)
            smooth=np.convolve(coverage,[.25,.5,.25],'same')
            j=49+np.argmax(smooth[49:68])
            if smooth[j]<.40:continue
            patch=np.ascontiguousarray(z[j-48:j+3])
            vals=np.zeros((3,9))
            for k,frac in enumerate([.38,.50,.62]):
                lib.measure(patch.ctypes.data,lo+(hi-lo)*frac,vals[k].ctypes.data)
            found,join,height,cx,tilt,hole,clip,area,gap=vals[1]
            status=np.where(vals[:,0],1+vals[:,1],0).astype(int)
            row=dict(page=page,quire=r.q,hand=r.hand,line=loc,word=w[0],gi=gi,form=c,opening=int(r.start),
                  initial=int(w[0]==loc+'.w1'),agree=int(bool(w[3]) and w[3]==w[4]),x=x,y=y,right=u,bottom=v,xh=h,
                  bridge=round(v-(78-j)*h/20,2),contrast=round(hi-lo,2),found=int(found),joined=int(join),
                  stable=int(len(set(status))==1),clipped=int(clip),height=height,center=cx,tilt=tilt,
                  hole=int(hole),area=int(area),gap=gap,clear=int(not vals[:,6].any()),loop=int(min(vals[:,5])>=8),angle=round(float(np.degrees(np.arctan(tilt*width/(h*(max(.05,height-gap)*2/3))))),2),states=''.join(map(str,status)),trust=','.join(trust or []))
            rows.append(row);pics.append(z)
    write(out/'glyphs.tsv',rows)
    np.save('/tmp/stroke-patches.npy',np.array(pics))
    print(len(rows),Counter((r['form'],r['states']) for r in rows).most_common(15))
if __name__=='__main__':run()
