"""A second search, for counts: the same split of people or things, at a different size.

46, 71, 38, 25 and 92, 142, 76, 50 share no number, but they are the same four shares. This finds blocks of
category counts whose shares agree in both columns, as closely as whole numbers allow.
"""
import re
from collections import defaultdict

_COUNT = re.compile(r"^\s*(\d{1,3}(?:,\d{3})+|\d{1,6})\s*(?:\(|$)")


def _count(cell):
    m = _COUNT.match(cell)
    return int(m.group(1).replace(",", "")) if m else None


def blocks(rows, categories=4, min_group=100):
    """Every stretch of `categories` rows in which two columns hold counts."""
    grid = [[_count(c) for c in r] for r in rows]
    out = []
    for i in range(len(grid) - categories + 1):
        part = grid[i:i + categories]
        width = min(len(r) for r in part)
        columns = [tuple(r[j] for r in part) for j in range(width)]
        good = [c for c in columns if all(v is not None for v in c) and sum(c) >= min_group and min(c) > 0]
        for a in range(len(good)):
            for b in range(a + 1, len(good)):
                if good[a] != good[b]:
                    out.append((good[a], good[b]))
    return out


def same_shares(x, y):
    a, b = sum(x), sum(y)
    # Rounding to whole numbers can move a count by half, no more.
    slack = 1e-9 if a == b else 0.5 / min(a, b) + 0.5 / max(a, b)
    return all(abs(u / a - v / b) <= slack for u, v in zip(x, y))


def compare_shares(papers, **kw):
    """Pairs of papers with blocks whose shares agree in both columns: {(p, q): set of block pairs}."""
    index, everything = defaultdict(list), []
    for p, paper in enumerate(papers):
        for t in paper["tables"]:
            for x, y in blocks(t["rows"], **kw):
                index[round(50 * x[0] / sum(x)), round(50 * y[0] / sum(y))].append(len(everything))
                everything.append((p, x, y))
    found = defaultdict(set)
    for (i, j), here in index.items():
        near = [k for di in (-1, 0, 1) for dj in (-1, 0, 1) for k in index.get((i + di, j + dj), ())]
        for a in here:
            p, x, y = everything[a]
            for b in near:
                q, u, v = everything[b]
                if q > p and same_shares(x, u) and same_shares(y, v):
                    found[p, q].add((x, y, u, v))
    return dict(found)
