from joint import *
def check():
    f=D/'bench/answers.json'
    assert sha(f)=='e54231c15f4c68a5785b68fd4cceabfb245dd609e83202d0672e3f49130940fe'
    t=json.loads(f.read_text());rows=[]
    for r in tsv(OUT/'predictions.tsv'):
        a=t[r['case']]
        ok=r['answer']=='reject' if a['kind']!='source' else all(str(a[k])==r[y] for k,y in [('kind','answer'),('book','book'),('direction','direction'),('offset0','offset0'),('rule','rule'),('step','a'),('text','text')])
        rows.append([r['case'],a['kind'],r['answer'],a['book'] if a['kind']=='source' else '-',a['rule'],a['step'],int(ok)])
    assert len(rows)==len(t)
    table('blind_scores.tsv','case true_type selected book rule parameter correct',rows)
    print(Counter((r[1],r[-1]) for r in rows))
if __name__=='__main__':check()
