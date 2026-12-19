"""Follow-up, after independent solver identified eight surviving assignments."""
import transfer as t
import csv
def allkeys():
    rows=list(csv.DictReader((t.D.parent/'psalm_check/keys.tsv').open(),delimiter='\t'))
    keys=sorted(set((r['key_deusmrpic'],r['deleted']) for r in rows if r['rep'] in ('0','-1')))
    assert len(keys)==8
    book=dict(t.verses());s=book['21.2']
    extra={'next':s[19:],'omit_in':s[21:],'question':s[23:],'verse3':book['21.3'],'origin':s}
    results=[]
    for v in ['ZL','IT']:
        seq=list(t.segment(v))
        for key,nulls in keys:
            t.KEY=dict(zip(key,'deusmrpic'))
            t.NULL=nulls
            assert sorted(set(t.ABC)-t.KEY.keys()-set(nulls))==t.FREE
            for scope,phrases,parts in [
                ('rest',book,[r for r in seq if r[0]!='f114v']),
                ('full',extra,seq)]:
                found=t.search(phrases,parts)
                if scope=='rest':
                    m=max(r[1] for r in found)
                    found=[r for r in found if r[1]==m]
                results.extend([(v,key,scope,*r) for r in found])
                print(v,key,scope,[(r[1],r[0]) for r in found][:6],flush=True)
    t.write('allkeys.tsv',results,'edition key_deusmrpic scope verse matched goal page dir first last erase raw assigned')
if __name__=='__main__':allkeys()
