from common import *


def pinned(lines,rng):
    for page,name,ws,true in lines:
        new=[]
        for valid,g in itertools.groupby(ws,key=bool):
            sub=list(g)
            if valid and len(sub)>3:
                mid=sub[1:-1]
                rng.shuffle(mid)
                sub[1:-1]=mid
            new+=sub
        yield page,name,new,true


def main():
    winners=json.loads(Path('selected.json').read_text())
    lines=sample('ms')[0][2]
    pages=extract(lines,'collapse',freqs('ms'))
    assert all(winners[case]['rule']=='collapse' and winners[case]['reverse'] and
               winners[case]['lang']=='it' for case in ('ms','shuffle'))
    keys=[encode(winners[case]['key'],ABC) for case in ('ms','shuffle')]
    def both(parts):
        seq=[encode(b[::-1],EVA) for b,_,_ in parts]
        return [score([key[s] for s in seq],model('it')[1])['gain'] for key in keys]
    true=both(pages)
    rng=random.Random(6268)
    freq=freqs('ms')
    simulated=np.array([both(extract(pinned(lines,rng),'collapse',freq)) for _ in range(199)])
    out=[dict(key=case,gain=true[i],shuffled=simulated[:,i].mean(),
              p=(1+sum(simulated[:,i]>=true[i]))/200) for i,case in enumerate(('ms','shuffle'))]
    print(out)
    write(out,'edges.tsv')


if __name__=='__main__':
    main()
