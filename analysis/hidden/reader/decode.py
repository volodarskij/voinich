"""Blind page reader. With no --pads argument no pad file is accessed."""
import argparse
import csv
import json
from pathlib import Path
import sys
import zlib

import numpy as np
import torch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reverse" / "neural"))
from model import ABC, BOS, EOS, encode, restore

SIZE = 35
BITS = SIZE * 8
PRECISION = 512
CUTOFF = 1 << 64


def unpack(packet):
    if len(packet) != SIZE or not 1 <= packet[0] <= 30:
        return None
    end = packet[0] + 1
    data = packet[1:end]
    if zlib.crc32(data) != int.from_bytes(packet[end:end + 4], "big"):
        return None
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None


def parity(rows):
    digits = [ABC.index(w[0]) % 2 for row in rows for w in row]
    return np.packbits(digits[:BITS], bitorder="big").tobytes()


@torch.inference_mode()
def interval(net, lang, rows):
    layout = [dict(head=j % 5 == 0, end=j % 5 == 4, words=row)
              for j, row in enumerate(rows)]
    tokens = encode(dict(lang=lang, lines=layout))
    logits, _ = net(tokens[:, None, :-1], state=None)
    probabilities = logits[:, 0].softmax(-1).numpy()
    counts = np.zeros((BOS + 1, EOS + 1), dtype=np.float64)
    expected = np.zeros_like(counts)
    left, right = 0, 1 << PRECISION
    for (prev, symbol), p in zip(tokens[:, [0, -1]].tolist(), probabilities):
        corrected = p * (4 + counts[prev]) / (4 + expected[prev])
        corrected /= corrected.sum()
        weights = np.maximum(1, np.floor(32768 * corrected + 0.5).astype(np.int64))
        if prev == BOS:
            weights[EOS] = 0
        cdf = weights.cumsum()
        upper = int(cdf[symbol])
        lower = upper - int(weights[symbol])
        total = int(cdf[-1])
        width = right - left
        right = left + width * upper // total
        left += width * lower // total
        counts[prev, symbol] += 1
        expected[prev] += p
        if right - left < CUTOFF:
            break

    capacity = PRECISION - (left ^ (right - 1)).bit_length()
    if capacity < BITS:
        return None, capacity
    return (left >> (PRECISION - BITS)).to_bytes(SIZE, "big"), capacity


def decode(net, page, pad=None):
    rows = page["lines"]
    if (page["lang"] not in ("A", "B") or len(rows) != 30 or
            any(len(row) != 10 or not all(row) for row in rows)):
        raise ValueError(f"Invalid page layout {page['id']}")
    packet, capacity = interval(net, page["lang"], rows)
    hits = set()
    for method, raw in (("parity", parity(rows)), ("interval", packet)):
        if raw is None:
            continue
        for masked, mask in enumerate((bytes(SIZE), pad)):
            if mask is None:
                continue
            data = bytes(x ^ y for x, y in zip(raw, mask, strict=True))
            message = unpack(data)
            if message is not None:
                hits.add((method, masked, message))

    # Do not choose arbitrarily if more than one candidate passes.
    method, mask, message = hits.pop() if len(hits) == 1 else ("none", 0, "")
    return page["id"], method, mask, message, capacity


def run(challenge, output, pads=None):
    masks = {}
    if pads is not None:
        with pads.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                mask = bytes.fromhex(row["pad"])
                if len(mask) != SIZE or row["id"] in masks:
                    raise ValueError(f"Invalid pad for {row['id']}")
                masks[row["id"]] = mask

    net = restore("ZL", 0).double().eval()
    seen = set()
    answers = []
    with challenge.open(encoding="utf-8") as stream:
        for line in stream:
            page = json.loads(line)
            key = page["id"]
            if key in seen:
                raise ValueError(f"Duplicate page {key}")
            seen.add(key)
            answers.append(decode(net, page, masks.get(key)))

    with output.open("w", encoding="utf-8", newline="") as stream:
        eol = "\r\n" if any("\r" in row[3] for row in answers) else "\n"
        writer = csv.writer(stream, delimiter="\t", lineterminator=eol)
        writer.writerow(("id", "method", "mask", "message", "capacity"))
        writer.writerows(answers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("challenge", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pads", type=Path)
    args = parser.parse_args()
    run(args.challenge, args.output, args.pads)
