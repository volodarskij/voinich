"""Check the pooled age arithmetic, and show sensitivity to the calibration curve.
The official calendar intervals are in c14.tsv. This is an illustrative Gaussian
calibration in conventional BP (not a rerun of OxCal or an independent measurement).
"""
from extract import readtab,write
from pathlib import Path
from math import exp,sqrt,erfc,pi,log
from bisect import bisect_left
from hashlib import sha256
import sys
HASH={'intcal04.14c':'e119d6235e11a08414aa75aae66db5d2ccfa6dfd75c77ce874f6af1d1c7838f8',
      'intcal20.14c':'974a66649f2ac8a53e6c99e256b019ac6982f999b12dcf7193162d4c1c09168e'}
def pool(rows):
    pts=[(float(r['age_BP']),1/float(r['sd_BP'])**2) for r in rows]
    w=sum(w for t,w in pts)
    mean=sum(t*w for t,w in pts)/w
    sd=sqrt(1/w)
    chi=sum((t-mean)**2*w for t,w in pts)
    return mean,sd,chi
def curve(path):
    assert sha256(path.read_bytes()).hexdigest()==HASH[path.name],path
    base={}
    for line in path.read_text().splitlines():
        if line.lstrip().startswith('#') or not line.strip():continue
        cal,t,s=map(float,line.split(',')[:3])
        base[int(1950-cal)]=(t,s)
    years=sorted(base)
    val={}
    for year in range(1000,1801):
        i=bisect_left(years,year)
        a,b=years[i-1:i+1];frac=(year-a)/(b-a)
        val[year]=tuple(u+(v-u)*frac for u,v in zip(base[a],base[b]))
    return val
def calibrate(curve,age,sd):
    raw={}
    for yr,(mu,s) in curve.items():
        var=sd**2+s**2
        raw[yr]=exp(-.5*(age-mu)**2/var)/sqrt(var)
    tot=sum(raw.values())
    return {k:v/tot for k,v in raw.items()}
def high_density(prob,q=.954):
    # Take all annual cells above cutoff, including ties. Report separate modes.
    keys=sorted(prob,key=prob.get,reverse=True)
    mass=0
    for y in keys:
        mass+=prob[y]
        if mass>=q:break
    years=sorted(i for i in prob if prob[i]>=prob[y])
    spans=[]
    for i in years:
        if spans and i==spans[-1][1]+1:
            spans[-1][1]=i
            spans[-1][2]+=prob[i]
        else:spans.append([i,i,prob[i]])
    return ' '.join(f'{a}-{b}:{s*100:.2f}' for a,b,s in spans)
def main(base):
    meta=readtab('c14.tsv')
    cleaned=[r for r in meta if r['solvent']=='1']
    other=[r for r in meta if r['leaf']!='68' or r['solvent']=='0']
    series={}
    for key,records in [('pooled',cleaned),('counterfactual68',other)]:
        mean,sd,chi=pool(records)
        p=erfc(sqrt(chi/2))+sqrt(2*chi/pi)*exp(-chi/2) # d.f.=3
        print(key,mean,sd,chi,p)
        series[key]=(round(mean),round(sd))
    assert series['pooled']==(516,18)
    series.update({r['code']:(int(r['age_BP']),int(r['sd_BP'])) for r in meta})
    rows=[]; pdf={}
    for name in HASH:
        model=curve(base/name)
        for key,(age,sd) in series.items():
            prob=calibrate(model,age,sd)
            vals=dict(series=key,curve=name,age_BP=age,sd_BP=sd,HD68=high_density(prob,.682),
                      HD95=high_density(prob),mass_1404_1438=f"{sum(prob[y] for y in range(1404,1439)):.6f}")
            rows.append(vals)
            if key=='pooled':
                pdf[name]=prob
                print(vals)
    write('c14_check.tsv',rows)
    write('c14_density.tsv',[dict(AD=year,IntCal04=f"{pdf['intcal04.14c'][year]:.10g}",
          IntCal20=f"{pdf['intcal20.14c'][year]:.10g}") for year in range(1000,1801)])
if __name__=='__main__':main(Path(sys.argv[1]))
