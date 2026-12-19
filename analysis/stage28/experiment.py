"""Two masked words. Learn to assign them to their original positions."""
import math
import random
import time
from itertools import combinations
from pathlib import Path
import json

from boundaries import fit, eo_case
import torch
from torch import nn
import torch.nn.functional as F

# Whole quires grouped by size. Same partitions in both editions.
FOLDS = ('T', 'MA', 'GFDON', 'CEBHSQ')
TEST_SEED = 28311
WIDTH = 160
NCHARS = 10
BATCH = 128


def choices(words):
    return [(i, j) for i, j in combinations(range(1, len(words)-1), 2)
            if words[i] and words[j] and words[i] != words[j]]


def cases(lines, rng):
    for k, (q, p, a) in enumerate(lines):
        options = choices(a)
        if options:
            i, j = rng.choice(options)
            yield (q, p, str(k), (a, i, (), j))


def word_code(w):
    # ID 0 = padding, 27 = illegible, 28 = mask. Preserve initial and final letters.
    if not w:
        return (27,) * (2*NCHARS)
    digits = [ord(c)-96 for c in w]
    assert len(digits) <= 2*NCHARS and all(1 <= i <= 26 for i in digits)
    return tuple((digits+[0]*NCHARS)[:NCHARS] + (digits[::-1]+[0]*NCHARS)[:NCHARS])


def pack(records, device):
    # A row index and a position index for each mask. The two words may be
    # in the same or in distinct lines for the supplementary e/o probe.
    contexts, slots, answers = [], [], []
    for _, _, _, (a, i, b, j) in records:
        x = len(contexts)
        contexts.append(a)
        if b:
            contexts.append(b)
        y = len(contexts)-1
        slots.append(((x, i), (y, j)))
        answers.append((a[i], (b or a)[j]))
    codes = {w: word_code(w) for line in contexts for w in line}
    pad = (0,) * (2*NCHARS)
    steps = max(map(len, contexts))
    data = [[codes[w] for w in r] + [pad]*(steps-len(r)) for r in contexts]
    s = torch.tensor(slots, dtype=torch.long, device=device)
    x = torch.tensor(data, dtype=torch.long, device=device)
    x[s[:,:,0], s[:,:,1]] = 28
    candidates = torch.tensor([[codes[w] for w in pair] for pair in answers],
                              dtype=torch.long, device=device)
    return x, s, candidates


class Restore(nn.Module):
    """Bidirectional Transformer. Each blank is scored against both words."""
    def __init__(self):
        super().__init__()
        self.char = nn.Embedding(29, 8, padding_idx=0)
        self.word = nn.Sequential(nn.Linear(NCHARS*16, WIDTH), nn.LayerNorm(WIDTH))
        self.pos = nn.Embedding(32, WIDTH)
        self.local = nn.Linear(3*WIDTH, WIDTH)
        self.blocks = nn.ModuleList([
            nn.TransformerEncoderLayer(WIDTH, 4, 4*WIDTH, dropout=.1,
                                      activation='gelu', batch_first=True, norm_first=True)
            for _ in range(3)])
        self.readout = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, WIDTH))

    def embed(self, x):
        return self.word(self.char(x).flatten(-2))

    def forward(self, x, slots, candidates):
        pad = x[:,:,0] == 0
        w = self.embed(x).masked_fill(pad.unsqueeze(-1), 0.)
        # Include explicit neighbours. No inputs from the two hidden words.
        z = F.pad(w, (0,0,1,1))
        h = self.local(torch.cat((z[:,:-2], w, z[:,2:]), dim=-1))
        h = h + .25*self.pos(torch.arange(h.size(1), device=x.device))
        for layer in self.blocks:
            h = layer(h, src_key_padding_mask=pad)
        c = self.readout(h[slots[:,:,0], slots[:,:,1]])
        v = self.embed(candidates)
        # Exact antisymmetry when the two candidates are exchanged.
        return ((c[:,0]-c[:,1]) * (v[:,0]-v[:,1])).sum(-1) / math.sqrt(WIDTH)


def split(lines, held):
    tr = [x for x in lines if x[0] not in held]
    te = [x for x in lines if x[0] in held]
    assert tr and te and not ({p for _,p,_ in tr} & {p for _,p,_ in te})
    return tr, te


def train(lines, held, epochs, seed, device, log=False):
    tr, te = split(lines, held)
    torch.manual_seed(seed)
    rng = random.Random(seed)
    net = Restore().to(device)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.00055, weight_decay=.02)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs, eta_min=.00008)
    history = []
    start = time.perf_counter()
    for epoch in range(epochs):
        examples = list(cases(tr, rng))
        rng.shuffle(examples)
        # One context per train example. Sort into short batches to limit padding.
        examples.sort(key=lambda r: len(r[3][0])//4)
        batches = [examples[k:k+BATCH] for k in range(0, len(examples), BATCH)]
        rng.shuffle(batches)
        net.train()
        losses = []
        for batch in batches:
            x, slots, candidates = pack(batch, device)
            optimizer.zero_grad(set_to_none=True)
            logits = net(x, slots, candidates)
            loss = F.softplus(-logits).mean()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.)
            optimizer.step()
            losses.append(loss.detach()*len(batch))
        scheduler.step()
        bits = float(torch.stack(losses).sum())/len(examples)/math.log(2)
        if not math.isfinite(bits):
            raise FloatingPointError('Training diverged')
        history.append(bits)
        if log:
            print(f'{held} {epoch+1}/{epochs}    {bits:.4f} bits    {time.perf_counter()-start:.1f} s', flush=True)
    return net, history


@torch.no_grad()
def measure(net, rows, baseline, device):
    net.eval()
    out = []
    for k in range(0, len(rows), BATCH):
        batch = rows[k:k+BATCH]
        x, slots, candidates = pack(batch, device)
        margin = net(x, slots, candidates).cpu().tolist()
        for (q,p,key,example), val in zip(batch, margin):
            base = baseline(*example)
            if not (math.isfinite(val) and math.isfinite(base)):
                raise FloatingPointError('Non-finite score')
            out.append((q,p,key,round(val,7),round(base,7)))
    return out


def evaluate(lines, eo, held, epochs, seed, device, log=False):
    t = time.perf_counter()
    net, history = train(lines, held, epochs, seed, device, log)
    tr, te = split(lines, held)
    baseline = fit(tr)
    # Test pairs fixed per corpus. No resampling for different folds or seeds.
    test = [r for r in cases(lines, random.Random(TEST_SEED)) if r[0] in held]
    pairs = [(r[0],r[1],r[2],eo_case(r)) for r in eo if r[0] in held]
    main = measure(net, test, baseline, device)
    extra = measure(net, pairs, baseline, device)
    return net, dict(held=held, seed=seed, epochs=epochs, training_bits=history,
                     n_train=len(tr), n_test=len(te), main=main, eo=extra,
                     seconds=round(time.perf_counter()-t, 2))
