from common import *
def assess():
    f=ROOT/'blind/answers.json'
    assert digest(f)=='7d8c8684b45b3179563cebdd73f2644d0665c302ee4ffef8fb4cc4a905f02c65'
    answers=json.loads(f.read_text())
    rows=[]
    for r in csv.DictReader((ROOT/'predictions.tsv').open(),delimiter='\t'):
        a=answers[r['sample']]
        src=a['source']
        expected='reject' if not src else 'flip' if a['shifted'] else 'plain'
        right=r['model']==expected
        if src:
            right=right and r['book']==src['book'] and int(r['offset0'])==src['offset0'] and r['reading']==a['text']
        rows.append((r['sample'],a['kind'],expected,r['model'],int(right)))
    assert len(rows)==len(answers)==12 and all(row[-1] for row in rows)
    write('scores.tsv','sample fixture expected result correct',rows)
    print('Blind tests 12/12')
if __name__=='__main__':assess()
