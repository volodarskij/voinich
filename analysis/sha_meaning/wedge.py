"""Angular contrast of two converging strokes. Hold out repeated captions."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import csv, ctypes as ct, subprocess, tempfile
from pathlib import Path
import cv2,numpy as np
from stars import RDIR, BASE, marks, table
from rays import K,banned
from ray_score import develop

SIZE=112


def compile_wedge(tmp):
    lib=Path(tmp)/'w.so'
    subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared',str(BASE/'wedge.cpp'),'-o',str(lib)],check=True)
    obj=ct.CDLL(str(lib))
    fun=obj.wedges
    fun.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p]
    fun.restype=None
    def measure(frame,x,y):
        data=frame[y-SIZE:y+SIZE,x-SIZE:x+SIZE]
        assert data.shape==(2*SIZE,2*SIZE)
        bg=np.percentile(data,72)
        ink=np.require(np.clip((bg-data)/max(6.,bg-np.percentile(data,14)),-.5,2.7),np.float32,['C_CONTIGUOUS'])
        size=ink.shape[1]
        point=ink.ctypes.data+ink.itemsize*(size*SIZE+SIZE)
        out=np.zeros((14,6),np.float32)
        fun(point,size,out.ctypes.data)
        assert np.isfinite(out).all()
        return out
    return measure


def compute():
    cv2.setNumThreads(1)
    records=marks();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        solver=compile_wedge(tmp)
        for oid in sorted(set(r[4] for r in records)):
            frame=cv2.imread(str(RDIR/'scans'/(oid+'.jpg')),cv2.IMREAD_GRAYSCALE)
            assert frame is not None
            for r in records:
                name,_,_,card,resource,x,y,ok=r[:8]
                if not x or oid!=resource:continue
                ans=solver(frame,x,y)
                rows.append([name,card,*[round(float(a),6) for a in ans.ravel()]])
            del frame
    table('wedge_power.tsv','address card '+' '.join(str(i)+'_'+str(k) for i in range(14) for k in K),rows)


def get(rows):
    with (BASE/'wedge_power.tsv').open() as fp:
        vals={r['address']:np.array([[float(r[str(i)+'_'+str(k)]) for k in K] for i in range(14)]) for r in csv.DictReader(fp,delimiter='\t')}
    m=np.stack([vals[r[0]] for r in rows])
    z=(m-m.mean(axis=2,keepdims=True))/(m.std(axis=2,keepdims=True)+.015)
    win=m==m.max(axis=2,keepdims=True)
    return {'wedge':np.concatenate([z[:,:6],win[:,:6]],axis=1).transpose(0,2,1),
            'flex':np.concatenate([z[:,6:],win[:,6:]],axis=1).transpose(0,2,1)}


if __name__=='__main__':
    compute()
    develop(get,['prior wedge','prior plain wedge','prior plain wedge path','prior plain other wedge path',
                'prior plain other path wedge shape','plain wedge path'],'wedge_cv.tsv')
    develop(get,['prior flex','prior flex wedge','prior flex wedge path','prior flex wedge path plain',
                 'prior flex wedge path plain other','flex wedge path plain'],'flex_cv.tsv')
