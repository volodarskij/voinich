"""Generate private in-memory fixtures, then check both CLI modes in a scratch directory."""
import csv
from itertools import accumulate
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import zlib

import torch

from decode import ABC, restore, unpack

rng = random.Random(183463)
here = Path(__file__).resolve().parent


def frame(raw):
    return bytes([len(raw)]) + raw + zlib.crc32(raw).to_bytes(4, "big") + rng.randbytes(30 - len(raw))


def parity_words(packet):
    bits = f"{int.from_bytes(packet, 'big'):0280b}" + "0" * 20
    return [ABC[int(b)] + "edy" for b in bits]


@torch.inference_mode()
def arithmetic_words(net, packet, lang):
    # Independent sender, one recurrent step at a time.
    point = int.from_bytes(packet + rng.randbytes(29), "big")
    a, b = 0, 2 ** 512
    stats = {}
    memory = None
    words = []
    for pos in range(300):
        start, end = pos % 10 == 0, pos % 10 == 9
        first, last = pos % 50 < 10, pos % 50 >= 40
        flags = [lang == "A", lang == "B", start, end, first, last, start and first, end and last]
        prev = 19
        word = ""
        while b - a >= 2 ** 64:
            inputs = torch.tensor([[[prev, *flags]]], dtype=torch.long)
            y, memory = net(inputs, memory)
            p = y[0, 0].softmax(0).tolist()
            history = stats.setdefault(prev, [])
            adjusted = [q * (4 + sum(j == i for j, _ in history)) /
                        (4 + sum(s[i] for _, s in history)) for i, q in enumerate(p)]
            total = sum(adjusted)
            weights = [max(1, int(32768 * q / total + .5)) for q in adjusted]
            if prev == 19:
                weights[19] = 0
            bounds = [a + m * (b - a) // sum(weights) for m in accumulate(weights, initial=0)]
            idx = next(i for i in range(20) if bounds[i] <= point < bounds[i + 1])
            a, b = bounds[idx:idx + 2]
            history.append((idx, p))
            if idx == 19:
                break
            word += ABC[idx]
            prev = idx
        words.append(word or "ody")
    assert a <= point < b and b - a < 2 ** 64
    return words


def main():
    assert unpack(frame(b"")) is None
    assert unpack(frame(b"\xff")) is None
    changed = bytearray(frame(b"hello"))
    changed[1] ^= 1
    assert unpack(changed) is None
    assert unpack(frame(b"q")) == "q"

    net = restore("ZL", 0).double().eval()
    pages, masks, expected = [], [], {}
    for key, method, masked, lang, message in [
            ("k1", "interval", 1, "A", "за окном снег"),
            ("k2", "none", 0, "A", ""),
            ("k3", "parity", 1, "B", "Y"),
            ("k4", "parity", 0, "B", "Ω\t123\n😀\r끝"),
            ("k5", "interval", 0, "B", "z" * 30)]:
        pad = rng.randbytes(35)
        packet = frame(message.encode())
        if masked:
            packet = bytes(p ^ q for p, q in zip(packet, pad))
        if method == "interval":
            words = arithmetic_words(net, packet, lang)
        else:
            words = parity_words(packet)
        pages.append(dict(id=key, lang=lang, lines=[words[j:j+10] for j in range(0, 300, 10)]))
        masks.append(key + "\t" + pad.hex())
        expected[key] = method, str(masked), message

    with tempfile.TemporaryDirectory(dir=here) as folder:
        scratch = Path(folder)
        challenge = scratch / "fixtures.jsonl"
        challenge.write_text("".join(json.dumps(p) + "\n" for p in pages))
        pads = scratch / "fixtures.tsv"
        pads.write_text("id\tpad\n" + "\n".join(reversed(masks)) + "\n")
        for unlock in (False, True):
            output = scratch / "answers.tsv"
            cmd = [sys.executable, "-B", here / "decode.py", challenge, output]
            subprocess.run(cmd + (["--pads", pads] if unlock else []), check=True)
            with output.open(newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            assert [r["id"] for r in rows] == list(expected)
            for row in rows:
                goal = expected[row["id"]]
                if goal[1] == "1" and not unlock:
                    goal = "none", "0", ""
                assert (row["method"], row["mask"], row["message"]) == goal, row
                assert 280 <= int(row["capacity"]) <= 512
            print("Synthetic CLI test passed", len(rows), "pages, pads", unlock)


if __name__ == "__main__":
    main()
