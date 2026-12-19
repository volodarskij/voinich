"""Page LSTM. Feature construction is identical in estimation and simulation."""
from pathlib import Path
import hashlib
import json
import math
import random
import sys
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from corpus import ABC, FOLDS, pages

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
# Input and output are distinct alphabets. A word boundary closes the old
# word as output and opens a fresh word with its own features as input.
BOS = EOS = len(ABC)
GAP = BOS + 1
IGNORE = -100
WIDTH, BATCH, STEPS, EPOCHS = 96, 32, 96, 24


def need(ok, message):
    if not ok:
        raise ValueError(message)


def locations(page):
    """Yield only features known from the layout, plus the word slot itself."""
    lang = [int(page["lang"] == g) for g in "AB"]
    lines = page["lines"]
    for j, line in enumerate(lines):
        top = j == 0 or line["head"] or lines[j - 1]["end"]
        last = j == len(lines) - 1 or line["end"] or lines[j + 1]["head"]
        for i, w in enumerate(line["words"]):
            a, b = i == 0, i == len(line["words"]) - 1
            yield j, i, w, lang + [a, b, top, last, a and top, b and last]


def encode(page):
    rows = []
    for _, _, word, flags in locations(page):
        if not word:
            rows.append([GAP, *flags, IGNORE])
        else:
            codes = [BOS, *(ABC.index(c) for c in word), EOS]
            rows.extend([a, *flags, b] for a, b in zip(codes, codes[1:]))
    return torch.tensor(rows, dtype=torch.long)


class Writer(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(GAP + 1, 24)
        self.memory = nn.LSTM(32, WIDTH)
        self.dropout = nn.Dropout(.12)
        self.readout = nn.Linear(WIDTH, EOS + 1)
        with torch.no_grad():
            self.memory.bias_hh_l0[WIDTH:2*WIDTH].zero_()
            self.memory.bias_ih_l0[WIDTH:2*WIDTH].copy_(torch.linspace(.5, 4., WIDTH))

    def forward(self, x, state=None):
        t = x[..., 0]
        features = torch.cat([self.embedding(t), x[..., 1:9].float()], dim=-1)
        h, state = self.memory(features, state)
        y = self.readout(self.dropout(h))
        y[..., EOS].masked_fill_(t == BOS, -torch.inf)
        return y, state


def pack(encoded, seed):
    """Place each whole page in one stream, clearing both states at its first block."""
    rng = random.Random(seed)
    streams = [[] for _ in range(BATCH)]
    for page in sorted(encoded, key=lambda p: len(p) * rng.uniform(.25, 1.75), reverse=True):
        dest = min(streams, key=len)
        dest.extend((i, chunk) for i, chunk in enumerate(page.split(STEPS)))
    n = max(map(len, streams))
    grid = torch.zeros((n, STEPS, BATCH, 10), dtype=torch.long)
    grid[..., -1] = IGNORE
    carry = torch.zeros(n, 1, BATCH, 1)
    for j, stream in enumerate(streams):
        for k, (i, chunk) in enumerate(stream):
            grid[k, :len(chunk), j] = chunk
            carry[k, 0, j, 0] = i > 0
    return grid, carry


def filename(ed, fold):
    return D / "weights" / f"{ed}_{fold}.pt"


def training_set(ed, fold):
    train = [p for p in pages(ed) if p["q"] not in FOLDS[fold]]
    need({p["q"] for p in train} == set("".join(FOLDS)) - set(FOLDS[fold]), "training fold")
    return train


def provenance(train):
    data = json.dumps(train, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def train_one(ed, fold):
    started = time.monotonic()
    train = training_set(ed, fold)
    encoded = [encode(p) for p in train]
    seed = 35200 + 10 * int(ed == "IT") + fold
    torch.manual_seed(seed)
    model = Writer()
    opt = torch.optim.AdamW(model.parameters(), lr=.005, weight_decay=.01)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EPOCHS - 1, eta_min=.0004)
    losses = []
    for epoch in range(EPOCHS):
        grid, carry = pack(encoded, seed * 100 + epoch)
        state = None
        total = 0.
        for block, keep in zip(grid, carry):
            if state is not None:
                state = tuple(t.detach() * keep for t in state)
            opt.zero_grad(set_to_none=True)
            logits, state = model(block[..., :-1], state)
            loss = F.cross_entropy(logits.flatten(0, 1), block[..., -1].flatten(),
                                   ignore_index=IGNORE, reduction="sum")
            (loss / (BATCH * STEPS)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
            total += loss.item()
        if epoch < EPOCHS - 1:
            schedule.step()
        losses.append(total / (grid[..., -1] != IGNORE).sum().item() / math.log(2))
        if epoch in (0, 11, 23):
            print(ed, fold, epoch + 1, "train bit/token", round(losses[-1], 4),
                  round(time.monotonic() - started, 1), "s", flush=True)
    path = filename(ed, fold)
    path.parent.mkdir(exist_ok=True)
    torch.save(dict(params=model.state_dict(), excluded=FOLDS[fold], ed=ed, seed=seed,
                    train_sha256=provenance(train), train_loss=losses), path)


def restore(ed, fold):
    payload = torch.load(filename(ed, fold), map_location="cpu", weights_only=True)
    need(payload["excluded"] == FOLDS[fold] and payload["ed"] == ed, "wrong checkpoint")
    need(payload["train_sha256"] == provenance(training_set(ed, fold)), "training set changed")
    model = Writer()
    model.load_state_dict(payload["params"])
    return model.eval()


if __name__ == "__main__":
    edition = sys.argv[1]
    need(edition in ("ZL", "IT"), "expected ZL or IT")
    for k in range(len(FOLDS)):
        train_one(edition, k)
