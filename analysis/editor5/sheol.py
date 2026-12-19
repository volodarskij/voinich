"""Follow-up, explicitly excluding the two originally noticed tokens."""
from sources import *
HINTS=('f99r.16.w7','f104v.27.w6')
def code(s):
    return hashlib.sha256(('sheol.20261215.'+s).encode()).hexdigest()
def draw():
    options=[]
    for r in read(OUT/'plumes_scope.tsv'):
        f=fol(r['p']);gx=f['glyphs'][int(r['j'])];i=gx[0];w=f['words'][i];old=f['words'][i-1]
        if i==0 or old[1]!=w[1] or not w[3].startswith('qo') or r['word'] in HINTS or not r['obox']:continue
        if int(r['j'])>0 and f['glyphs'][int(r['j'])-1][0]==i:continue
        options.append(dict(**r,prev=old[3],key=int(old[3].endswith('sheol')),section=f['section'],sheet=f['bifolio']))
    sel=[r for r in options if r['key']];ctrl=[r for r in options if not r['key']]
    sample=[]
    for n,r in enumerate(sel,1):
        def distance(c):
            return (int(c['hand']!=r['hand']),int(c['section']!=r['section']),int(c['p']!=r['p']),int(c['eva'][2:3]!=r['eva'][2:3]),int(c['sheet']!=r['sheet']),int(c['checked']!=r['checked']),abs(len(c['eva'])-len(r['eva'])),code(c['word']+r['word']))
        pair=sorted(ctrl,key=distance)[:2]
        for c in pair:ctrl.remove(c)
        sample+=[dict(**x,set=n)for x in [r]+pair]
    final=[dict(number=j+1,**r)for j,r in enumerate(sorted(sample,key=lambda x:code(x['word'])))]
    write(OUT/'sheol_draw.tsv',final)
    return final
def reveal():
    data=read(OUT/'sheol_draw.tsv')
    outcomes=read(IN/'blind.tsv')
    assert set(r['number'] for r in data)==set(r['number']for r in outcomes)
    new=[dict(r,label=next(t['label'] for t in outcomes if t['number']==r['number']))for r in data]
    write(OUT/'sheol_checked.tsv',new)
    results=[]
    for role,rows in [('case',[t for t in new if t['key']=='1']),('control',[t for t in new if t['key']=='0'])]:
        for label,sub in [('all',rows),('exact_sets',[r for r in rows if any(t['set']==r['set'] and t['prev']=='sheol' for t in new)])]:
            results.append(dict(group=role,sample=label,n=len(sub),sets=len(set(r['set'] for r in sub)),clear=sum(t['label']=='yes'for t in sub),maybe=sum(t['label']=='maybe'for t in sub),bad=sum(t['label']=='bad'for t in sub)))
    write(OUT/'sheol_summary.tsv',results)
if __name__=='__main__':
    draw()
    if (IN/'blind.tsv').exists():reveal()
