#!/usr/bin/env python3
"""Перепроверить опубликованные результаты на разрешённых выборках."""
import csv
import json
import zlib
from collections import Counter
from pathlib import Path
from reader import ONES, predict, read_packet

base = Path(__file__).resolve().parent
for split, name in [("train", "blank"), ("dev", "predictions")]:
    with (base.parent / "public" / (split + ".jsonl")).open(encoding="utf-8") as src:
        pages = [json.loads(line) for line in src if line.strip()]
    with (base / (name + ".tsv")).open(encoding="utf-8") as src:
        rows = list(csv.DictReader(src, delimiter="\t"))
    assert len(pages) == len(rows) == len({r["id"] for r in rows})
    signals, style, changed, controls = Counter(), Counter(), 0, 0
    for page, row in zip(pages, rows):
        score, message, signal = predict(page)
        assert (page["id"], f"{score:.7f}", message, signal) == tuple(row[k] for k in ("id", "score", "message", "signal"))
        signals[signal] += 1
        words = [w for line in page["lines"] for w in line]
        bits = [int(w[0] in ONES) for w in words]
        # Контроли с нарушенной ориентацией или с другой границей слова.
        for alt in [bits[1:] + bits[:1], bits[::-1], [1-b for b in bits], [int(w[-1] in ONES) for w in words]]:
            assert not read_packet(alt)
            controls += 1
        if message:
            style[page["lang"]] += 1
            payload = message.encode()
            wire = bytes([len(payload)]) + payload + zlib.crc32(payload).to_bytes(4, "big")
            assert "".join(map(str, bits))[:len(wire)*8] == "".join(f"{c:08b}" for c in wire)
            assert read_packet(bits[:8*len(wire)]) == message
            for i in range(8, 8*len(wire)):
                bits[i] ^= 1
                assert not read_packet(bits)
                bits[i] ^= 1
                changed += 1
    print(split, signals, style, "score >= 0.5", sum(float(r["score"]) >= .5 for r in rows), "controls", controls, "bit flips", changed)
