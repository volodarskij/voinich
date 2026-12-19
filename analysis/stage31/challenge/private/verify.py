"""Audit the sealed files, independent of generator code or its random streams."""
import collections
import hashlib
import json
from pathlib import Path
import re

base = Path(__file__).resolve().parent


def read(name):
    return json.loads((base / name).read_text(encoding="utf-8"))


trials, key, audit = read("../trials.json"), read("key.json"), read("audit.json")
assert len(trials) == len(key) == len(audit["trials"]) == 60
training, testing = set(audit["training"]), set(audit["testing"])
assert len(training) == 47 and len(testing) == 19 and not training & testing
positions = collections.Counter()
for i, (t, k, row) in enumerate(zip(trials, key, audit["trials"]), 1):
    assert i == t["id"] == k["id"] == row["id"]
    assert set(t) == {"id", "labels", "articles"}
    assert set(k) == {"id", "family", "answer"}
    labels, bodies = t["labels"], t["articles"]
    assert len(labels) == len(set(labels)) == len(bodies) == 17
    assert all(type(b) is list and len(b) == 80 for b in bodies)
    assert all(re.fullmatch(r"[a-z]+", word) for b in [labels] + bodies for word in b)
    if k["answer"] is None:
        assert k["family"] in {"model", "positions"} and row["body_source"] is None
        continue
    a, b = row["label_source"], row["body_source"]
    assert a[:12] == b[:12] and sorted(a) == sorted(b)
    assert set(a[:12]) <= training and set(b[12:]) <= testing
    assert [b.index(name)-12 for name in a[12:]] == k["answer"]
    assert sorted(k["answer"]) == list(range(5))
    positions.update(enumerate(k["answer"]))
assert positions == {(i, j): 8 for i in range(5) for j in range(5)}
if (base / "SHA256SUMS").exists():
    for line in (base / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split()
        assert hashlib.sha256((base / filename).read_bytes()).hexdigest() == digest
print("Verified 60 trials, all key directions and source partitions.")
