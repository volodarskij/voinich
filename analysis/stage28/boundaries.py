"""Local baseline based on the last and first letters of adjacent words."""
from collections import Counter
from math import log


def fit(lines):
    """Return the natural log ratio of original to swapped boundary scores.

    Use joint boundary counts with additive 0.5 smoothing. Normalizers
    cancel since the two alternatives have the same valid boundaries.
    """
    counts = Counter((left[-1], right[0]) for _, _, words in lines
                     for left, right in zip(words, words[1:]) if left and right)

    def products(words, edits):
        # Multiplying doubled counts gives exact ties, including reordered edges.
        original = swapped = 1
        edges = {k for position in edits for k in (position - 1, position)}
        for k in edges:
            if not 0 <= k < len(words) - 1:
                continue
            left, right = words[k], words[k+1]
            if left and right:
                original *= 2 * counts[left[-1], right[0]] + 1
                swapped *= 2 * counts[edits.get(k, left)[-1], edits.get(k+1, right)[0]] + 1
        return original, swapped

    def score(a, i, b, j):
        """Exchange a[i] and b[j], or a[i] and a[j] when b is empty."""
        u, v = a[i], (b or a)[j]
        if not u or not v or u == v:
            return 0.0
        if b:
            p, q = products(a, {i: v})
            r, s = products(b, {j: u})
            return log(p * r) - log(q * s)
        p, q = products(a, {i: v, j: u})
        return log(p) - log(q)

    return score


def eo_case(row):
    """Convert a pair from pairs.build to the four arguments of score."""
    _, _, _, a, b, x, y = row
    i, j = (k for seq, alt in ((a, x), (b, y))
            for k, (src, dst) in enumerate(zip(seq, alt)) if src != dst)
    return a, i, b, j
