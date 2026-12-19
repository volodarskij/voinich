from sample import *
def run():
    k={r['task']:r for r in get('key')}
    g=defaultdict(Counter)
    for r in get('answers'):
        d=k[r['task']]
        assert d['inserted']==r['items']
        m=g[d['source']];m['n']+=1
        report=int(r['report'])
        m['report']+=report
        m['means_t']+=report*int(r['guessed_p']=='t')
        m['means_e']+=report*int(r['guessed_e']=='1')
        if d['p_means']:
            a=int(r['guessed_p']==d['p_means'])
            b=int(r['guessed_e']==d['e'])
            m['orientation']+=a;m['expansion']+=b;m['both']+=a*b
            m['solved']+=report*a*b;m['false']+=report*(1-a*b)
        else:m['false']+=report
    labels='n report means_t means_e false orientation expansion both solved'
    out=[[name]+[c[k] if k in c or s<5 else '' for s,k in enumerate(labels.split())] for name,c in sorted(g.items())]
    print('source',labels)
    for r in out:print(*r)
    tbl('artificial','source '+labels,out)
if __name__=='__main__':run()
