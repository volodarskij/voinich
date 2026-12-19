"""Build the local, offline inspection page with measured input and generated keys."""
from pathlib import Path
import csv,json
D=Path(__file__).resolve().parent
def table(name):return list(csv.DictReader((D/'out'/name).open(),delimiter='\t'))
rows=table('six_keys.tsv')
assert len(rows)==8 and all(x['expected']==rows[0]['expected'] and x['left']==x['right']=='0' for x in rows)
keys=[{k:v for k,v in (s.split('=') for s in x['mapping'].split())} for x in rows]
sh=table('six_shuffle.tsv')
assert len(sh)==40 and sum(int(x['max'])>0 for x in sh[1:])==23
data=dict(keys=keys,target=rows[0]['expected'].split())
(D/'f111r.html').write_text((D/'display.template').read_text().replace('/*DATA*/',json.dumps(data,ensure_ascii=False)))
def readwhere(path):
    return list(csv.DictReader((D/path).open(),delimiter='\t'))
rows=readwhere('psalm_check/keys.tsv')
sets=[[(r['key_deusmrpic'],r['deleted']) for r in rows if r['rep']==rep] for rep in ('0','-1')]
assert sets[0]==sets[1] and len(set(sets[0]))==8
words=[r['eva'] for r in table('fixed.tsv')][3:9]
assert words==['qopchedy','qopchedy','qokchedy','shody','qotaiin','ofcheds']
for alph,nulls in sets[0]:
    key=dict(zip(alph,'DEUSMRPIC'))
    message=''.join(key[c] for w in words for c in w if c not in nulls)
    assert message.startswith('DEUSDEUSMEUSRESPICEU')
trans=table('allkeys.tsv')
assert len(set(x['key_deusmrpic'] for x in trans))==8
for subset,n in [('rest',10),('next',5),('verse3',8)]:
    assert max(int(r['matched']) for r in trans if subset in (r['scope'],r['verse']))==n
css=(D/'display.template').read_text().split('<style>')[1].split('</style>')[0]
(D/'f114v.html').write_text((D/'psalm.template').read_text().replace('/*BASE*/',css).replace('/*DATA*/',json.dumps(dict(keys=sets[0],words=words))))
