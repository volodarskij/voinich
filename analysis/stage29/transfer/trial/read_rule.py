"""Apply the rule in RULE.md to each sample record in file order."""
import csv
from pathlib import Path

here = Path(__file__).resolve().parent
with (here / "sample.tsv").open(encoding="utf-8", newline="") as source, (
    here / "answer.tsv"
).open("w", encoding="utf-8", newline="") as target:
    rows = csv.DictReader(source, delimiter="\t")
    out = csv.writer(target, delimiter="\t", lineterminator="\n")
    out.writerow(["id", "pred"])
    for row in rows:
        hit = any("p" in group or "f" in group for group in row["body"].split(" "))
        out.writerow([row["id"], int(hit)])
