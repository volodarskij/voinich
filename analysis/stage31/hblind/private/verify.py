"""Read-only checks on the final files, including independent decoding and replay."""
import collections
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode = True
import build as gen

HERE = Path(__file__).resolve().parent
P,Q,K = gen.P, gen.Q, gen.K


def load(path):
    return json.loads((HERE / path).read_text(encoding="utf-8"))


def decode(log, family):
    reverse = family == "suffix_noise"
    def orient(s):
        return s[::-1] if reverse else s
    book = {orient(w): ch for ch,options in log["table"].items() for w in options}
    book.update({orient(w): "" for w in log["nulls"]})
    assert sorted(log["table"]) == list(gen.ABC)
    assert len(book) == (74 if reverse else 52)
    singles = {w for w in book if len(w)==1}
    assert len(singles) == dict(homophones=18, digraphs=0, suffix_noise=14)[family]
    if family == "digraphs":
        for j in (0,1):
            assert all(sum(w[j] == c for w in book)==2 for c in gen.ABC)
    assert all(w[0] not in singles for w in book if len(w)==2)
    def word(s):
        assert re.fullmatch("[a-z]+",s)
        s, result = orient(s), []
        while s:
            j = 1 if s[0] in singles else 2
            result.append(book[s[:j]])
            s = s[j:]
        return orient("".join(result))
    return word


def main():
    for path,sha in load("hashes.json").items():
        assert gen.digest(HERE/path)==sha, path
    for path,sha in gen.PLAN["source_sha256"].items():
        assert gen.digest(gen.BASE/path)==sha, path
    audit, keys, trials = load("audit.json"), load("key.json"), load("../trials.json")
    assert len(keys)==len(trials)==len(audit["trials"])==60
    sources = {lang:gen.corpus(lang) for lang in gen.PLAN["languages"]}
    expected = [(lang,mode,cond) for lang in sources
                for mode,counts in gen.PLAN["conditions_per_language"].items()
                for cond,n in counts.items() for _ in range(n)]
    gen.rng("order").shuffle(expected)
    split_sizes, position = {}, [[0]*Q for _ in range(Q)]
    for lang,(_, split,_) in sources.items():
        assert split==audit["splits"][lang]
        assert set(split[0]).isdisjoint(split[1])
        split_sizes[lang]=list(map(len,split))
    for i,(trial,key,log,(lang,mode,cond)) in enumerate(zip(trials,keys,audit["trials"],expected),1):
        assert i==trial["id"]==key["id"]==log["id"]
        assert set(trial)=={"id","labels","articles"}
        assert (trial,key,log)==gen.trial(i,lang,mode,cond,sources[lang])
        data, split, _ = sources[lang]
        read = decode(log,mode)
        assert [read(w) for w in trial["labels"]]==[data[k][0] for k in log["labels"]]
        articles = [[read(w) for w in row] for row in trial["articles"]]
        for name in ("labels","donors"):
            ids = log[name]
            assert len(set(ids))==P+Q
            assert set(ids[:P])<=set(split[0]) and set(ids[P:])<=set(split[1])
        if cond=="paired":
            ans = key["answer"]
            assert sorted(ans)==list(range(Q))
            for j,a in enumerate(ans):
                position[j][a]+=1
            by_label = articles[:P]+[articles[P+a] for a in ans]
            assert by_label==[data[k][1] for k in log["labels"]]
        else:
            assert key["answer"] is None
            assert set(log["labels"]).isdisjoint(log["donors"])
            for lo,hi in [(0,P),(P,P+Q)]:
                donors = [data[k][1] for k in log["donors"][lo:hi]]
                actual = articles[lo:hi]
                if cond=="disjoint":
                    assert sorted(actual)==sorted(donors)
                else:
                    for col in range(K):
                        assert sorted(row[col] for row in actual)==sorted(row[col] for row in donors)
                    assert not set(map(tuple,donors)).intersection(map(tuple,actual))
    print("ok", len(trials), split_sizes, position)


if __name__=="__main__":
    main()
