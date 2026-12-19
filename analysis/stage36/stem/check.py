"""Diagnostic summaries, with explicit counts for all subsets."""
import measure as m
from source import load
from statistics import median
import math
rows = load(m.D / 'measure.tsv')
caps = load(m.D / 'caps.tsv')
extra = load(m.D / 'extended.tsv')

def valid(r):
    return math.isfinite(float(r['gap']))

def summary(group):
    a = [float(r['gap']) for r in group if valid(r)]
    if not a:
        return len(group),0,None,None,None
    return (len(group),len(a),min(a),median(a),max(a))

for name,fn in [('all',lambda t:True),('opening lines',lambda t:t['paragraph']=='1'),
                ('sh only',lambda t:t['glyph']=='sh'), ('ch only',lambda t:t['glyph']=='ch'),
                ('ZL=IT on target word',lambda t:t['ZL']==t['IT'])]:
    print(name,'total n min median max')
    for kind in ['space','inside','innerP','otherP','leadP','pilot']:
        group=[r for r in rows if r['kind']==kind and fn(r)]
        print(kind,*summary(group))
print('same pages as leadP')
for p in sorted({r['page'] for r in rows if r['kind']=='leadP'}):
    print(p,[(kind,summary([t for t in rows if t['page']==p and t['kind']==kind])[:4]) for kind in ['leadP','innerP','space']])
print('po extra')
for kind in ['leadP','innerP']:
    print(kind,*summary([r for r in extra if r['kind']==kind and r['cohort']=='po']))
print('caps counts for 45, 55, 65, 80 px by box and visual anchor')
for group in ('leadP','innerP','moreInner','pilot'):
    for glyph in ('ch sh','o','all'):
        g=[x for x in caps if x['kind']==group and (glyph=='all' or x['glyph'] in glyph.split())]
        print(group,glyph,len(g),*[ [sum(int(x[k])>=a for x in g) for a in [45,55,65,80]] for k in ('beyond','visual') ])
print('long caps in first words with pch/psh, by visual anchor')
for x in caps:
    if x['kind']=='leadP' and x['glyph'] in ('ch','sh') and int(x['visual'])>=55:
        print(x['id'],x['visual'],x['beyond'],x['file'])
