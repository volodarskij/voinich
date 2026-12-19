from common import *


def read(path):
    with open(path) as stream:
        return list(csv.DictReader(stream,delimiter='\t'))


def run():
    winners=json.loads(Path('selected.json').read_text())
    for case in CASES:
        validation=read(case+'_validation.tsv')
        assert len(validation)==112
        selected=max(validation,key=lambda r:float(r['gain']))
        assert selected['key']==winners[case]['key']
        assert sorted(selected['key'])==sorted(ABC)
    assert all(float(row['gain'])<0 for tb in ['ms_validation.tsv','index_ms.tsv'] for row in read(tb))
    assert len(read('index_ms.tsv'))==68
    records=read('test.tsv')
    for row in records:
        if row['case'].startswith('hidden'):
            enc=sample(row['case'])[1]
            assert ''.join(enc[c] for c in winners[row['case']]['key'])==EVA
            assert row['letters']==row['exact']=='10668'
        else:
            assert float(row['gain'])<0
    assert read('index_scores.tsv')[-1]['correct']=='10668'
    align=read('alignment.tsv')
    original={(row.name,str(i+1)):w for row in corpus.iv.read('ZL') if row.q=='T'
              and row.kind.startswith('P') for i,w in enumerate(row.words) if w}
    assert len(align)==len(original)==10668
    groups=read('ms_output.tsv')
    stream={}
    for row in align:
        w=original.pop((row['line'],row['index']))
        raw=re.sub(r'(.)\1+',r'\1',w)[::-1]
        assert w==row['eva'] and raw==row['selected']
        assert raw.translate(str.maketrans(EVA,winners['ms']['key']))==row['output']
        stream[row['group']]=stream.get(row['group'],'')+row['output']
    for group in groups:
        assert stream[group['group']]==group['decoded']==re.sub(r'[\[\] ]','',group['split'])
    print('Checks passed. All 10668 source addresses verified.')


if __name__=='__main__':
    run()
