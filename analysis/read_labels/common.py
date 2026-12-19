"""Imports are relative to the project. Original data are read only."""
import csv
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "sha_meaning"
sys.path.insert(0, str(HERE.parent / "stage35"))
from iv import read

def rows(path):
    with open(path, encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src, delimiter="\t"))

def write(name, columns, data):
    with (HERE/name).open("w", encoding="utf-8", newline="") as dst:
        out = csv.writer(dst, delimiter="\t", lineterminator="\n")
        header = columns.split()
        out.writerow(header)
        for rec in data:
            assert len(rec) == len(header), (rec, header)
            out.writerow([format(float(x), ".11g") if isinstance(x, (float,np.floating)) else x for x in rec])

META = {r["page"]:r for r in rows(OLD / "page_meta.tsv")}
def sheet(address):
    return META[address.split(".")[0]]["bifolio"]

def group(seq, key):
    groups = defaultdict(list)
    for r in seq:
        groups[key(r)].append(r)
    return groups
