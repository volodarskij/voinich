"""Line corpora for stage 28. Empty strings mark uncertain word positions."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import re
from string import ascii_lowercase

ROOT = Path(__file__).resolve().parents[2]
KEY = 'dxertfhyongzcpqljwiavbmusk'  # Random(28).sample(ascii_lowercase, 26)


def _edition(name):
    parser = ROOT / 'analysis/stage27/switch/check.py'
    spec = spec_from_file_location('stage27_switch', parser)
    check = module_from_spec(spec)
    spec.loader.exec_module(check)
    meta, pages = check.read_ivtff(check.IT if name == 'it' else check.ZL)
    return [(meta[p][0], p, tuple(line)) for p, lines in pages.items()
            if meta[p][2] in ('A', 'B') for line in lines if any(line)]


def _caesar():
    raw = (ROOT / 'data/ref/latin.txt').read_text(encoding='utf8')
    books = re.findall(r'Caesar: Bellum Gallicum [IVX]+\b.*?\[ 1 ?\] 1 '
                       r'(.*?) Caesar The Latin Library', raw, re.S)
    if len(books) != 3:
        raise ValueError('Expected Caesar, De bello Gallico I–III')
    return re.findall('[a-z]+', ' '.join(books).lower())


def _latin(rows):
    text = _caesar()
    sizes = Counter()
    for _, p, words in rows:
        sizes[p] += sum(map(bool, words))
    # Keep whole pages spread over the manuscript, tracking the cumulative
    # target fraction. Read Caesar in order once, never cycling the text.
    ratio = len(text) / sum(sizes.values())
    selected = set()
    used = seen = 0
    for p, size in sizes.items():
        seen += size
        if used + size <= len(text) and used + size / 2 <= seen * ratio:
            selected.add(p)
            used += size
    cipher = str.maketrans(ascii_lowercase, KEY)
    stream = iter(text)
    return [(q, p, tuple(next(stream).translate(cipher) if w else '' for w in words))
            for q, p, words in rows if p in selected]


def _shuffle(rows):
    rng = Random(2801)
    roles = defaultdict(list)
    for _, p, words in rows:
        for i, w in enumerate(words):
            if w:
                roles[p, i == 0, i == len(words)-1].append(w)
    for group in roles.values():
        rng.shuffle(group)
    return [(q, p, tuple(roles[p, i == 0, i == len(words)-1].pop() if w else ''
                         for i, w in enumerate(words))) for q, p, words in rows]


def load(name: str) -> list[tuple[str, str, tuple[str, ...]]]:
    """Return (quire, page, words) rows in manuscript order, A/B P0 only."""
    if name in ('zl', 'it'):
        return _edition(name)
    if name == 'latin':
        return _latin(_edition('zl'))
    if name == 'shuffle':
        return _shuffle(_edition('zl'))
    raise ValueError(f'Unknown corpus {name!r}')
