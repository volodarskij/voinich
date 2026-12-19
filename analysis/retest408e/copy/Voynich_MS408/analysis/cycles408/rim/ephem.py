"""Test the literal sky interpretation. Python environment as in EPHEMERIS.md.
No access to system ephemerides, no network. Daily all-sky reference grid."""
from geometry import *
import swisseph as swe
from importlib.metadata import version
from itertools import product
assert version('pysweph')=='2.10.3.6' and swe.version=='2.10.03'
PLANETS='TJMSVmL'
IDS=(swe.SATURN,swe.JUPITER,swe.MARS,swe.SUN,swe.VENUS,swe.MERCURY,swe.MOON)
BODIES=['Saturn','Jupiter','Mars','Sun','Venus','Mercury','Moon']
FLAGS=swe.FLG_MOSEPH|swe.FLG_SPEED
swe.set_ephe_path(str(H/'cache'))
def jd(y):return int(swe.julday(y,1,1,12,swe.JUL_CAL))
def date(t):
    y,m,d,h=swe.revjul(float(t),swe.JUL_CAL)
    return f'{y:04}-{m:02}-{d:02} {int(h):02}:{int(h*60)%60:02}:{int(h*3600)%60:02}'
YEARS=[(1001,1500),(1300,1450),(1404,1438)]
GRID=np.arange(jd(1001),jd(1501))
SPEED=np.array([4.]*6+[20.])
def angle(x):return (x+180.)%360.-180.
def target(k):
    f=rows('fit')[1-k]
    d=int(f['direction']);c=int(f['offset'])-1
    s=f['selected']
    return np.array([(c+s.index(p)*d)%12 for p in PLANETS])
def states(t):
    z=[];s=[]
    for p in IDS:
        v,flags,w=swe.calc_ut(float(t),p,FLAGS)
        assert flags==FLAGS and not w,(t,p,flags,w)
        z.append(v[0]);s.append(v[3])
    return z,s
def sample_dates(t):
    v=np.array([states(u) for u in t],float)
    assert np.all(np.abs(v[:,1])<SPEED)
    return v[:,0],v[:,1]
def grid(refresh=False):
    f=H/'cache/ephem.npy'
    if refresh or not f.exists():
        f.parent.mkdir(exist_ok=True,parents=True)
        v=np.concatenate([np.array([states(u) for u in t],float) for t in np.array_split(GRID,10)])
        np.save(f,v)
    else:v=np.load(f,allow_pickle=False)
    assert v.shape==(len(GRID),2,7)
    assert np.all(np.abs(v[:,1])<SPEED)
    return v[:,0],v[:,1]
def groups(selector):
    t=np.flatnonzero(selector)
    if not len(t):return []
    return np.split(t,np.flatnonzero(np.diff(t)>1)+1)
def encode(zz):
    # Occupancy by sign; both bit masks and a 12-sector binary pattern.
    return np.bitwise_or.reduce(1<<zz,axis=-1)
def word(mask):
    return ''.join(str((int(mask)>>i)&1) for i in range(12))
def reference():
    z,v=grid(refresh=True)
    out=[]
    print(len(GRID),'max speeds',np.max(abs(v),0),flush=True)
    for i,p in enumerate(PLANETS):
        speed=np.abs(v[:,i]);elong=np.abs(angle(z[:,i]-z[:,3]))
        j=np.argmax(elong)
        out.append([p,GRID[0],GRID[-1],len(GRID),speed.max(),date(GRID[np.argmax(speed)]),elong[j],date(GRID[j]),SPEED[i]])
    table('speeds','planet jd_start jd_end days max_deg_day when_speed max_longitude when_longitude limit',out)
    shifts=[];samples=[];detail=[]
    zz=(z/30).astype(int);mask=encode(zz)
    for a,b in YEARS:
        inside=(GRID>=jd(a))&(GRID<jd(b+1))
        for k,label in enumerate(['Cologne','other']):
            goal=target(k)
            print(label,a,b,goal)
            for delta in range(12):
                g=(goal+delta)%12
                cols=(zz==g[None,:])
                tagged=cols.all(1)&inside
                anon=(mask==encode(g))&inside
                matched=cols[inside].sum(1)
                shifts.append([a,b,label,delta,' '.join(map(str,g+1)),word(encode(g)),inside.sum(),tagged.sum(),
                               len(groups(tagged)),anon.sum(),len(groups(anon)),matched.max(),(matched==matched.max()).sum()])
                if delta==0:
                    for variant,selector in [('fixed',tagged),('no_names',anon)]:
                        for group in groups(selector):
                            samples.append([a,b,label,variant,date(GRID[group[0]]),date(GRID[group[-1]]),len(group),
                                            ' '.join(map(str,zz[group[0]]+1))])
                    detail.append([a,b,label,inside.sum(),*np.bincount(matched,minlength=8)])
    table('date_counts','start stop model days n0 n1 n2 n3 n4 n5 n6 n7',detail)
    table('shifts_sky','start stop model offset goal mask days tagged runs_tagged anonymous runs_anonymous most n_of_most',shifts)
    table('daily','start stop model convention first last n arrangement',samples)
    for z in shifts:
        if not z[3]:print(*z[:3],*z[6:])
if __name__=='__main__':reference()
