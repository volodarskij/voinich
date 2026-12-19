"""Independent arithmetic and count checks using only the standard library."""
from pathlib import Path
import math,csv,hashlib,sys,json
from collections import Counter
H=Path(__file__).resolve().parent
def read(n):
    with (H/(n+'.tsv')).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
def validate_plans(folder):
    for line in (folder/'plan.sha256').read_text().splitlines():
        dig,name=line.split(None,1)
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==dig,name
def mask(pos):return ''.join(str(int(j in pos)) for j in range(1,13))
def check():
    validate_plans(H)
    a=read('caps')
    assert len(a)==46 and sum(int(r['peaks'])>=2 for r in a)==43 and sum(int(r['steep'])>=2 for r in a)==42
    assert [int(r['cap']) for r in a if r['after']=='f']==[36]
    assert ''.join(r['after'] for r in a[24:32])=='ypypypyp'
    gaps=[float(a[j+6]['angle'])-float(a[j]['angle']) for j in [24,25]]
    assert list(map(lambda x:round(x,2),gaps))==[35.02,35.85] and round(sum(gaps)/2,2)==35.44
    assert max(float(r['max_span']) for r in read('bounds') if r['class']!='all')<42.2
    assert [int(r['hidden']) for r in read('fold') if r['sample']=='all' and int(r['permitted'])]==[4,5,6]
    assert len(read('robust'))==135
    assert len(read('loci'))==71 and len(read('pointers'))==190
    assert len(read('joint_align'))==54 and min(float(r['p']) for r in read('joint_align'))==.0581
    marks={int(r['view']) for r in read('loci') if r['class']=='between'}
    ink={int(r['id']) for r in read('faces') if r['red']=='1'}
    assert mask(marks)=='101011110010' and mask(ink)=='101010011010'
    assert sorted(ink.symmetric_difference({1,3,5,7,9,11}))==[7,8]
    red=[r for r in read('red_area') if int(r['r'])>=35]
    assert len(red)==972 and all(r['test']==r['expected'] for r in red)
    density=Counter(r['method'] for r in read('band') if r['score']=='mean' and r['bits']==mask(marks))
    assert density=={'variance':324,'jump':150}
    home='MVmLSmVMJTTJ'
    possibilities=[]
    for first in range(12):
        for d in (1,-1):
            order=''.join(home[(first+d*i)%12] for i in range(12))
            if len({order[n-1] for n in marks})==7:possibilities.append((first+1,d,order))
    assert possibilities==[(10,1,'TTJMVmLSmVMJ'),(11,-1,'TTJMVmSLmVMJ')]
    for q in read('room'):
        if q['mode']=='all':assert [q[m] for m in 'total houses plus_swap both'.split()]==['792','336','32','24']
        if q['mode']=='body':assert [q[m] for m in 'total houses plus_swap both'.split()]==['15','7','2','1']
    signs=read('print_signs');planets=read('print_planets');results=read('placement')
    assert len(signs)==48 and len(planets)==28 and len(results)==96
    for p in read('prints'):
        y=p['year'];folder=H.parent/'inputs'/'BSB'
        for name,key in [(y+'.jpg','image_sha256'),(p['book']+'.json','manifest_sha256')]:
            assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==p[key]
        ss=[r for r in signs if r['year']==y];assert [int(r['place']) for r in ss]==list(range(1,13))
        occupied=set()
        for r in (v for v in planets if v['year']==y):
            s,=[s for s in ss if (float(r['theta'])-float(s['start']))%360<(float(s['end'])-float(s['start']))%360]
            assert s['place']==r['place'] and s['id']==r['sign_number']
            occupied.add(int(s['place']))
        for q in (r for r in results if r['year']==y):
            have={i+1 for i in range(12) if (int(q['start'])-1+i*int(q['direction']))%12+1 in occupied}
            assert q['rotated']==mask(have)
            assert int(q['matched'])==len(have & marks) and int(q['mismatches'])==len(have^marks)
    assert [(r['year'],r['start'],r['direction']) for r in results if r['agreements']=='12']==[('1494','5','1'),('1500','5','1')]
    assert all(r['passed']==r['n']=='120' for r in read('control_counts'))
    pairs=read('word_pairs')
    for r in read('matching'):
        if r['merge']!='0' or r['control']!='full' or r['score']!='similar':continue
        qq=[q for q in pairs if all(r[x]==q[x] for x in ('edition','series','merge')) and q['expected']=='1']
        assert len(qq)==5 and r['n']=='62370'
        assert abs(sum(1-int(q['distance'])/max(len(q['left']),len(q['right'])) for q in qq)/5-float(r['observed']))<1e-6
    successes=read('planet_names')
    assert len(successes)==2400 and all(r['ok']=='0' for r in successes)
    assert len(read('name_shuffles'))==8 and all(r['valid']=='0' and r['n']=='5040' for r in read('name_shuffles'))
    assert len(read('sign_names'))==256 and all(r['ok']=='0' for r in read('sign_names'))
    assert sum(int(r['tested']) for r in read('name_validation'))==15000
    assert not any(int(r['discrepancies']) for r in read('name_validation'))
    assert [(r['edition'],int(r['bounded'])) for r in read('candidate') if r['variant']=='okal']==[('ZL',135),('IT',137)]
    assert not any(int(r['full']) for r in read('linked') if r['same_planet']=='1')
    assert not read('solutions') and not read('other_sky')
    assert len(read('partial_sky'))==38 and all(float(r['lower'])>0 for r in read('partial_sky'))
    for r in read('date_counts'):
        n=sum(int(r['n'+str(j)]) for j in range(8))
        assert n==int(r['days']) and r['n6']==r['n7']=='0'
        if r['start']=='1001':assert n==182625
    assert len(read('best_date'))==6
    for r in read('best_date'):
        goals={'Cologne':[11,9,1,5,7,6,4],'other':[10,12,8,5,2,3,4]}[r['model']]
        dif=[abs((float(r[p])-(k-.5)*30+180)%360-180)-15 for p,k in zip('TJMSVmL',goals)]
        assert abs(max(dif)-float(r['upper']))<2.e-6
        assert all(abs(q-float(r['d'+p]))<2.e-6 for q,p in zip(dif,'TJMSVmL'))
        assert 21<float(r['lower'])<=float(r['upper'])<float(r['lower'])+.00002
    assert [(r['start'],r['model'],r['origin']) for r in read('free_phase') if float(r['lower_minus15'])<0]==[('1001','Cologne','print')]
    assert max(float(r['largest']) for r in read('ephemeris_deltas'))<.076
    print('f67r2 OK: 46 rim marks, 71 loci, 190 groups, 96 comparisons and 6 sky bounds')
if __name__=='__main__':check()
