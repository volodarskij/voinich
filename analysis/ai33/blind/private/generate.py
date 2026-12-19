"""Generate once with --init. The default action regenerates in memory and checks."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from string import ascii_lowercase as ABC
import argparse
import json
import re
import secrets
import unicodedata

HERE = Path(__file__).resolve().parent
REF = HERE.parents[3] / "data" / "ref"
PUBLIC = HERE.parent / "public" / "books.jsonl"
N = 16 * 12 * 8
# file, Gutenberg number, language, cases per class, cut left/right (tokens)
WORKS = [
    ("welsh", 9550, "English", 6, 6000, 18000),
    ("norwegian", 41287, "Dutch", 6, 8000, 18000),
    ("finnish", 7000, "Finnish", 6, 1500, 1000),
    ("portuguese", 3333, "Portuguese", 5, 1200, 1100),
    ("swedish", 30078, "Swedish", 4, 850, 800),
    ("polish", 31536, "Polish", 3, 1000, 2700),
]
FAMILIES = ("mono", "homo", "chunk", "copy", "local", "other")
OTHER = ("mixed", "column", "feedback")


def digest(data):
    return sha256(data).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def corpus(name, number, language):
    raw = (REF / (name + ".txt")).read_bytes()
    header, body, _ = re.split(r"\*\*\* ?(?:START|END) OF[^\n]*", raw.decode())
    assert "Language: " + language in header and f"#{number}]" in header
    text = body.lower().translate(str.maketrans({"ł": "l", "ß": "ss", "æ": "ae", "œ": "oe"}))
    text = "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))
    return digest(raw), re.findall("[a-z]+", text)


def alphabet(rng):
    return "".join(rng.sample(ABC, 26))


def transpose(words, a, b):
    table = str.maketrans(a, b)
    return [w.translate(table) for w in words]


def merge_pairs(words, count):
    units = [tuple(w) for w in words]
    rules = []
    for _ in range(count):
        pairs = Counter((a, b) for row in units for a, b in zip(row, row[1:])
                        if len(a) + len(b) <= 4)
        pair, _ = pairs.most_common(1)[0]
        rules.append(pair)
        for k, row in enumerate(units):
            if pair[0] not in row:
                continue
            res = []
            j = 0
            while j < len(row):
                if row[j:j + 2] == pair:
                    res.append("".join(pair))
                    j += 2
                else:
                    res.append(row[j])
                    j += 1
            units[k] = tuple(res)
    return units, rules


def encode_units(words, family, rng, meta):
    if family == "homo":
        top = Counter("".join(words)).most_common(rng.randint(3, 9))
        # Upper case labels are internal. Both labels decode to one source letter.
        alt = {ch: rng.uniform(.26, .74) for ch, _ in top}
        units = [[c.upper() if c in alt and rng.random() < alt[c] else c
                  for c in word] for word in words]
        meta["alternatives"] = alt
    else:
        units, meta["merges"] = merge_pairs(words, rng.randint(8, 24))
    ranks = Counter(c for row in units for c in row).most_common()
    alphabet_size = len(set("".join(words)))
    signs = alphabet(rng)[:alphabet_size]
    # Choose the number of short codes to limit the change in mean length.
    # All used signs are visible, and one sign cannot prefix two code lengths.
    target = sum(map(len, words)) * rng.uniform(.99, 1.08)
    def distance(short):
        return abs(sum(n * (1 if j < short else 2) for j, (_, n) in enumerate(ranks)) - target)
    short = min((n for n in range(1, alphabet_size)
                 if n + (alphabet_size - n) * alphabet_size >= len(ranks)), key=distance)
    prefixes = signs[short:]
    pool = [rng.sample(signs, alphabet_size) for _ in prefixes]
    long_codes = []
    for cycle in range(alphabet_size):
        order = rng.sample(range(len(prefixes)), len(prefixes))
        long_codes.extend(prefixes[i] + pool[i][cycle] for i in order)
    code = dict(zip((c for c, _ in ranks), list(signs[:short]) + long_codes))
    assert len(code) == len(ranks)
    meta["decode"] = {v: k.lower() for k, v in code.items()}
    coded = ["".join(code[c] for c in row) for row in units]
    return coded


def noisy_copy(words, rng, meta):
    letters = "".join(words)
    rate = rng.uniform(.34, .77)
    edit = rng.uniform(.42, .94)
    window = rng.choice([8, 17, 48, 96])
    meta.update(rate=rate, edit=edit, window=window)
    out = []
    for i in range(len(words)):
        if not i or rng.random() > rate:
            word = rng.choice(words)
        else:
            word = out[i - rng.randint(1, min(i, window))]
            if rng.random() < edit:
                j = rng.randrange(len(word))
                u = rng.random()
                if len(word) > 1 and u < .19:
                    word = word[:j] + word[j + 1:]
                elif u > .81:
                    word = word[:j] + rng.choice(letters) + word[j:]
                else:
                    word = word[:j] + rng.choice(letters) + word[j + 1:]
        out.append(word)
    return out


def markov(words, rng, meta):
    # Word lengths and letter contexts are sampled separately, without sentence order.
    order = rng.choice([1, 2, 2, 3])
    fallback = rng.uniform(.02, .19)
    meta.update(order=order, fallback=fallback)
    nxt = defaultdict(list)
    for w in words:
        s = "^" * order + w
        for i in range(order, len(s)):
            for k in range(order + 1):
                nxt[s[i-k:i]].append(s[i])
    out = []
    for _ in words:
        n = len(rng.choice(words))
        s = "^" * order
        for _ in range(n):
            k = order - int(rng.random() < fallback)
            while k and s[-k:] not in nxt:
                k -= 1
            s += rng.choice(nxt[s[-k:] if k else ""])
        out.append(s[order:])
    return out


def encode(words, family, rng, meta):
    if family in ("chunk", "homo"):
        return encode_units(words, family, rng, meta)
    mode = meta["mode"]
    if mode == "column":
        keys = [alphabet(rng) for _ in range(rng.choice([2, 4, 8]))]
        meta["keys"] = keys
        return [w.translate(str.maketrans(ABC, keys[i % len(keys)]))
                for i, w in enumerate(words)]
    if mode == "feedback":
        key = meta["key"] = alphabet(rng)
        step = meta["step"] = rng.choice([1, 3, 5, 7, 9, 11])
        out = []
        for w in words:
            code = ""
            previous = 0
            for c in w:
                code += key[(ABC.index(c) + step * previous) % 26]
                previous = ABC.index(c)
            out.append(code)
        return out
    if mode == "copy":
        words = noisy_copy(words, rng, meta)
    elif mode == "local":
        words = markov(words, rng, meta)
    elif mode == "mixed":
        pages = meta["message_pages"] = sorted(rng.sample(range(16), 8))
        mask = [i // 96 in pages for i in range(N)]
        filler = iter(noisy_copy([w for i, w in enumerate(words) if not mask[i]], rng, meta))
        words = [w if mask[i] else next(filler) for i, w in enumerate(words)]
    else:
        assert mode == "mono"
    meta["key"] = alphabet(rng)
    return transpose(words, ABC, meta["key"])


def check_decode(coded, words, meta):
    """Decode from private key only. Check each plaintext position that has a message."""
    if meta["mode"] in ("copy", "local"):
        return
    for i, word in enumerate(coded):
        if meta["mode"] == "mixed" and i // 96 not in meta["message_pages"]:
            continue
        if "decode" in meta:
            table = meta["decode"]
            plain = ""
            j = 0
            while j < len(word):
                size = 1 if word[j] in table else 2
                plain += table[word[j:j + size]]
                j += size
            assert j == len(word)
        elif "step" in meta:
            plain = ""
            last = 0
            for c in word:
                last = (meta["key"].index(c) - meta["step"] * last) % 26
                plain += ABC[last]
        else:
            key = meta["keys"][i % len(meta["keys"])] if "keys" in meta else meta["key"]
            plain = "".join(ABC[key.index(c)] for c in word)
        assert plain == words[i], (i, plain, words[i])


def generate(seed):
    def derived(tag):
        return digest(bytes.fromhex(seed) + b"\0" + tag.encode())
    books, sources, answers = [], {}, {}
    idx = 0
    source_hashes = set()
    for name, number, lang, count, left, right in WORKS:
        sha, stream = corpus(name, number, lang)
        sources[name] = dict(gutenberg=number, language=lang, sha256=sha, size=len(stream))
        n = count * len(FAMILIES)
        places = Random(derived(name + "/places")).sample(range(n), n)
        stride = (len(stream) - left - right) // n
        assert stride >= N
        for family in FAMILIES:
            for j in range(count):
                tag = f"{name}/{family}/{j}"
                uid = derived(tag + "/id")[:20]
                mode = family
                if family == "other":
                    mode = OTHER[idx % len(OTHER)]
                    idx += 1
                offset = Random(derived(tag + "/offset")).randint(0, stride - N)
                start = left + places.pop() * stride + offset
                words = stream[start:start + N]
                hashed = digest(" ".join(words).encode())
                assert hashed not in source_hashes and uid not in answers
                source_hashes.add(hashed)
                meta = dict(source=name, start=start, family=family, mode=mode, plain_sha256=hashed)
                answers[uid] = meta
                coded = encode(words, family, Random(derived(tag + "/key")), meta)
                assert len(coded) == N and all(re.fullmatch("[a-z]+", w) for w in coded)
                check_decode(coded, words, meta)
                lines = [" ".join(coded[k:k + 8]) for k in range(0, N, 8)]
                pages = [lines[k:k + 12] for k in range(0, len(lines), 12)]
                books.append(dict(id=uid, pages=pages))
    Random(derived("order")).shuffle(books)
    public = b"".join(map(canonical, books))
    files = {f: digest((HERE / f).read_bytes()) for f in ("generate.py", "score.py", "ПРОТОКОЛ.md")}
    key = canonical(dict(seed=seed, sources=sources, answers=answers, files=files,
                         books_sha256=digest(public)))
    return public, key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true", help="create files once, without overwriting")
    init = parser.parse_args().init
    if not __debug__:
        raise SystemExit("Run Python without -O")
    key_path = HERE / "key.json"
    commit = HERE / "SHA256SUMS"
    if init and any(p.exists() for p in (PUBLIC, key_path, commit)):
        raise SystemExit("Refusing to overwrite an existing trial")
    seed = secrets.token_hex(32) if init else json.loads(key_path.read_bytes())["seed"]
    public, key = generate(seed)
    sums = f"{digest(key)}  key.json\n{digest(public)}  ../public/books.jsonl\n".encode()
    for p, data in ((key_path, key), (commit, sums), (PUBLIC, public)):
        if init:
            with p.open("xb") as file:
                file.write(data)
        elif p.read_bytes() != data:
            raise SystemExit(f"Does not reproduce {p}")
    print(sums.decode(), end="")


if __name__ == "__main__":
    main()
