"""Decode independent blocks by joint consistency of eight adjacent pairs."""
from collections import defaultdict, Counter
from itertools import combinations
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent
SUB = set("oa ao ei ie tk kt yo sl ls rs nr".split())
SUFFIX = ("r", "in", "l", "iin")

def rows(file):
    with (HERE.parent / "packet" / file).open(encoding="utf-8") as stream:
        yield from csv.DictReader(stream, delimiter="\t")

def index_pairs():
    index = defaultdict(set)
    for row in rows("pages.tsv"):
        words = row["text"].split()
        for x, word in zip(words, words[1:]):
            if x == "?" or word == "?":
                continue
            for e in SUFFIX:
                if word.endswith(e) and len(word) > len(e):
                    index[word[:-len(e)]+"m",len(x)].add((x, row["id"], e))
    return index

def candidates(index, row):
    x, y = row["x"], row["y"]
    result = []
    for z, line, e in index[y, len(x)]:
        diff = [a+b for a,b in zip(z,x) if a != b]
        if not diff or (len(diff)==1 and diff[0] in SUB):
            result.append((line, e, bool(diff)))
    return result

def decode(index, records):
    assert len(records) == 8
    matches = [candidates(index, row) for row in records]
    for rule in ("r", "in", "conditional", "mixed"):
        for noise in (0,4):
            options = []
            for row, found in zip(records, matches):
                required = rule
                if rule == "conditional":
                    required = "in" if row["y"].endswith("im") else "l"
                options.append([{(line,e) for line,e,error in found
                                 if error == changed and (rule == "mixed" or e == required)}
                                 for changed in (False, True)])
            merged = [set() for _ in records]
            for changes in combinations(range(len(records)),noise):
                choices = [item[i in changes] for i,item in enumerate(options)]
                if all(choices):
                    for union, choice in zip(merged, choices):
                        union.update(choice)
            if all(merged):
                return (rule,noise), merged
    return ("reject",None), [set() for _ in records]

def main():
    blocks = defaultdict(list)
    for row in rows("notes.tsv"):
        blocks[row["book"]].append(row)
    index = index_pairs()
    counts = Counter()
    coverage = Counter()
    with (HERE / "answer.tsv").open("w",encoding="utf-8", newline="") as out:
        writer = csv.writer(out,delimiter="\t",lineterminator="\n")
        writer.writerow(["book","num","id","e"])
        for book, records in blocks.items():
            label, all_options = decode(index, records)
            counts[label] += 1
            for row, options in zip(records, all_options):
                coverage[len(options)] += 1
                chosen = next(iter(options)) if len(options) == 1 else ("-","-")
                writer.writerow([book,row["num"],*chosen])
    print(counts)
    print(coverage)

if __name__ == "__main__":
    main()
