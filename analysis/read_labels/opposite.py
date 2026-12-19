"""Independent check from raw shared readings, and the paired alternative."""
import csv
import json
from itertools import combinations
from screen import (HERE, PAIR, manuscript, arrange, groups, assign,
                    check_format, load_list, historical, trial_stream, cost, evidence, analyze)

def tsv(name,header,rows):
    with (HERE/name).open('w',encoding='utf-8',newline='') as f:
        out = csv.writer(f,delimiter='\t',lineterminator='\n')
        if header:
            out.writerow(header.split())
        out.writerows(rows)

def collect(name):
    with (HERE/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def test(rings,book,boards):
    expected = {(r['sample'],r['table'],int(r['order']),int(r['direction']),int(r['offset'])):
                (int(r['exceptions']),int(r['conflicts'])) for r in collect('dictionary_trials.tsv')}
    summary,report,best,proof = [],[],[],[]
    serial = arrange(rings,'linear',1,1)
    for trim in (False,True):
        dataset = 'strict_8' if trim else 'strict'
        names = {n:s for n,s in book.items() if not trim or not n.startswith(('f72v2.','f72v3.'))}
        g = groups(names)
        others = groups({n:s for n,s in names.items() if n not in PAIR})
        for method in ('linear','paired'):
            results = []
            for table,values in boards.items():
                for config,mapped in trial_stream(rings,values,method):
                    loss,pairs = cost(evidence(g,mapped))
                    if method=='linear':
                        assert expected[dataset,table,*config]==(loss,pairs)
                    ex,wrong = cost(evidence(others,mapped))
                    valid = mapped[PAIR[0]]==mapped[PAIR[1]]
                    report.append([dataset,method,table,*config,int(valid),mapped[PAIR[0]],mapped[PAIR[1]],loss,pairs,ex,wrong])
                    results.append((ex,wrong,valid,table,config,mapped))
            for require in (False,True):
                pool = [r for r in results if r[2] or not require]
                if not pool:
                    summary.append([dataset,method,'same',len(names)-2,len(others),0,0,'','','','','',''])
                    continue
                ex,bad,_,version,setting,mapping = min(pool,key=lambda r:r[:2])
                pick = 'same' if require else 'all'
                summary.append([dataset,method,pick,len(names)-2,len(others),len(pool),
                                sum(r[0]==0 for r in pool),ex,bad,version,*setting])
                for word,marks in evidence(others,mapping).items():
                    for address,value in marks.items():
                        best.append([dataset,method,pick,word,address,value,int(len(set(marks.values()))>1)])
    for sign,chain in serial.items():
        for i,n in enumerate(chain):
            proof.append([sign,i+1,n,book.get(n,''),*([values[sign][i] for values in boards.values()])])
    tsv('sequence.tsv','sign position id strict_eva egypt ptolemy_web ptolemy_M6',proof)
    tsv('opposite.tsv','sample method require slots types allowed compatible min_exceptions conflicts_at_min table order direction shift',summary)
    tsv('opposite_trials.tsv','sample method table order direction shift same a b exceptions conflicts other_exceptions other_conflicts',report)
    tsv('opposite_best.tsv','sample method require word id planet mixed',best)

def page_details(rings,labels,boards):
    """A small audit index for the three displayed orders on the local page."""
    data = {}
    observed = {(r['method'],r['table'],int(r['direction']),int(r['shift'])):r
                for r in collect('opposite_trials.tsv') if r['sample']=='strict' and r['order']=='1'}
    g = groups({n:s for n,s in labels.items() if n not in PAIR})
    assert sum(map(len,g.values()))==34
    for mode in ('egypt','ptolemy_web'):
        values = boards[mode]
        data[mode] = {}
        for delta,ordering,direction in ((8,'linear',1),(-8,'linear',-1),(1,'paired',1)):
            slots = arrange(rings,ordering,1,direction)
            i,j = (slots['Gemini'].index(loc) for loc in PAIR)
            assert j-i==delta
            row = []
            for start in range(30):
                turn = (start-i)%30
                known = observed[ordering,mode,direction,turn]
                mapped = assign(slots,values,turn)
                expected = values['Gemini']
                assert mapped[PAIR[0]]==expected[start] and mapped[PAIR[1]]==expected[(start+delta)%30]
                loss = cost(evidence(g,mapped))[0]
                assert loss==int(known['other_exceptions'])
                example = next(([word,a,mapped[a],b,mapped[b]] for word,addresses in g.items()
                                for a,b in combinations(addresses,2) if mapped[a]!=mapped[b]),None)
                row.append([loss,*example])
            data[mode][delta] = row
    (HERE/'other_readings.js').write_text('const otherReadings='+json.dumps(data,separators=(',',':'))+';\n',encoding='utf-8')

def controls(rings,labels):
    ordering = arrange(rings,'linear',1,1)
    sentinel = {k:[labels.get(loc,'?') for loc in v] for k,v in ordering.items()}
    for selected in [None,'test']:
        if selected:
            sentinel['Gemini'][ordering['Gemini'].index(PAIR[1])] = 'not_the_same'
        r = analyze(rings,labels,sentinel,fixed=True)
        assert r['best_minimum_exceptions']==int(bool(selected))
    valid = historical()['egypt']
    try:
        check_format(dict(valid,Aries=valid['Aries'][:-1]))
    except ValueError:
        pass
    else:
        raise AssertionError('short sign accepted')
    for board in historical().values():
        s = board['Gemini']
        assert all(s[k]!=s[(k+8)%30] and s[k]!=s[(k-8)%30] for k in range(30))
        assert sum(s[k]==s[(k+1)%30] for k in range(30))==25
    assert sum(map(len,groups(labels).values()))==37
    raw = (HERE/'../../data/voyn_101.txt').read_bytes().splitlines()
    gc = [r for r in raw if r.startswith(b'<72r2.2nd_ring>')]
    assert len(gc)==1
    positions = [i for i,f in enumerate(gc[0].split(b'>')[1].split(b'.'),1) if f==b'ohae9']
    assert positions==[6,15]
    print('Independent label dictionary, two orders, historical rows and technical controls OK')

if __name__=='__main__':
    rings,labels = manuscript()
    boards = historical()
    tsv('example.tsv',None,([sign,*v] for sign,v in boards['egypt'].items()))
    assert load_list(HERE/'example.tsv')==boards['egypt']
    test(rings,labels,boards)
    controls(rings,labels)
    page_details(rings,labels,boards)
