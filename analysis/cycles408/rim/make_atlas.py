"""Assemble the offline comparison from archived JPGs and tabulated measurements."""
import base64,json,hashlib
from geometry import H,B,read,rows
from core import ROOT
def near(name):return read('near/'+name+'.tsv')
def jpg(path,sha):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==sha and b[:2]==b'\xff\xd8'
    return 'data:image/jpeg;base64,'+base64.b64encode(b).decode()
def numeric(r,*fields):
    return [float(r[f]) if f=='angle' else round(float(r[f])) for f in (fields or 'image x y angle width height'.split())]
def pack():
    data={n:rows(n) for n in ('prints','print_rings','print_signs','print_planets','placement','orientation','faces','loci','sectors','caps','best_date','free_phase')}
    data.update({n:near(n) for n in ('rays','sun','large','little','wedges','dense','sparse','star_slots')})
    data['triangles']=[r for r in near('trace_vertices') if r['method']=='green']
    data['rms']=[(int(r['at']),float(r['phase']),float(r['rmse'])) for r in near('merge')
        if r['geometry']==r['harmonics']=='0' and r['point']=='middle' and r['scheme']!='skip']
    data['rmsstar']=[(int(r['line']),float(r['phase']),float(r['rmse'])) for r in near('star_fit')
        if r['geometry']=='0' and r['sample']=='mean' and r['model']!='absent']
    data['rawstar']=[(int(r['line']),float(r['phase']),float(r['rmse'])) for r in near('star_fit')
        if r['geometry']=='5' and r['sample']=='mean' and r['model']!='absent']
    assert [len(data[k]) for k in ('rms','rmsstar','rawstar')]==[18,18,18]
    ids=(194,195,196,203,205,207)
    imgs={int(r['image'])-1006000:[int(r['width']),int(r['height']),jpg(B/r['path'],r['sha256'])] for r in read('images.tsv') if int(r['image'])-1006000 in ids}
    for r in data['prints']:
        imgs[int(r['year'])]=[int(r['width']),int(r['height']),jpg(B/'inputs/BSB'/(r['year']+'.jpg'),r['image_sha256'])]
    data['imgs']=imgs
    names={'f67r1','f67r2','f67v1','f68r3'}
    bonus=('f72r2.8','f72r2.9','f72r2.10','f72r2.11','f72v1.16','f73v.27')
    data['words']={r['locus']:[r['ZL'],r['IT']] for r in read('reading.tsv') if r['page'] in names or r['locus'] in bonus}
    data['view']={r['locus']:numeric(r) for r in near('loci')}
    data['view'].update({'f67r2.'+r['number']:numeric(dict(r,image=194)) for r in rows('loci')})
    data['view'].update({'f68r3.'+r['number']:numeric(r) for r in near('r3_loci')+near('r3_small')})
    frames=rows('pointers')+near('pointers')+near('r3_all')
    data['groups']={}
    for r in frames:
        a=data['groups'].setdefault(r['locus'],[])
        assert len(a)+1==int(r['group'])
        a.append([r['normalized'],numeric(r)])
    assert len(frames)==386 and len(data['view'])==132
    data['view'].update({r['id']:numeric(dict(r,image=r['file'])) for r in read('study/zodiac_groups.tsv') if r['id'] in bonus})
    data['pairs']=[r for r in rows('matching') if r['score']=='similar' and r['control'] in ('full','marks') and r['merge']=='0']
    assert len(imgs)==10 and len(data['view'])==138 and len(data['pairs'])==12
    return data
def make():
    m=(H/'seven.template').read_text()
    for tag,file in [('STYLE','seven.css'),('SCRIPT','seven.js')]:
        assert '@@'+tag+'@@' in m
        m=m.replace('@@'+tag+'@@',(H/file).read_text())
    m=m.replace('@@DATA@@',json.dumps(pack(),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
    assert '@@' not in m
    path=ROOT/'Семь_подписей.html'
    path.write_text(m)
    print(path.name,path.stat().st_size)
if __name__=='__main__':make()
