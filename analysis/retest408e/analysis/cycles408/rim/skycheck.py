"""Check critical dates with an alternative implementation. Earth-centred."""
from ephem import *
import astronomy as ae
assert version('astronomy-engine')=='2.1.19'
def other(t):
    time=ae.Time(float(t)-2451545.)
    return np.array([ae.Ecliptic(ae.GeoVector(getattr(ae.Body,b),time,True)).elon for b in BODIES])
def main():
    z,v=grid()
    # Include the ends of all ranges, 500 equally numbered days for the
    # entire period, the minima, representative cases and extrema.
    opts=[]
    for y in range(1001,1501):opts.append([jd(y),'annual'])
    opts.extend([(GRID[-1],'annual')])
    opts.extend((float(q['jd']),'near') for q in rows('best_date'))
    opts.extend((float(GRID[abs(angle(z[:,i]-z[:,3])).argmax()]),'wide') for i in (4,5))
    opts.extend((float(GRID[abs(v[:,i]).argmax()]),'fast') for i in range(7))
    zz=(z/30).astype(int)
    for k in range(2):
        candidate=encode(zz)==encode(target(k))
        opts.extend((float(t),'no_names') for t in GRID[candidate])
    logs=[];summary=[];critical=[]
    for t,label in opts:
        ref=np.array(states(t)[0]);second=other(t)
        dif=angle(second-ref)
        for p,y,w,d in zip(PLANETS,ref,second,dif):
            logs.append([format(t,'.10f'),date(t),label,p,y,w,d])
        if label=='near':
            for k,tag in enumerate(('Cologne','other')):
                err=[max(abs(angle(q-(target(k)+.5)*30)))-15 for q in (ref,second)]
                critical.append([date(t),format(t,'.10f'),tag,*err,err[1]-err[0]])
    for k in PLANETS:
        q=[r for r in logs if r[3]==k]
        d=np.array([abs(r[-1]) for r in q])
        summary.append([k,len(q),len({r[0] for r in q}),d.max(),np.mean(d),np.median(d),q[d.argmax()][1]])
    print([(s[0],round(s[3],4)) for s in summary])
    table('ephemeris_validation','jd time sample planet swe engine diff',logs)
    table('ephemeris_deltas','planet n distinct largest mean median date',summary)
    table('critical','time jd model swe engine change',critical)
if __name__=='__main__':main()
