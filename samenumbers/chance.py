"""How surprising is it that two tables share these numbers?

background.json says how often a number turns up in a table, counted over tables from open-access
papers. From that we get the number of shared values chance would give (expected), and compare it
with what we see (shared). The answer is written in powers of ten: a surprise of 12 means that chance
gives this for at most about one pair of tables in 10^12, under the assumptions below.

Assumptions, all on the careful side:
* numbers in two tables on a related subject cluster, so every number is taken to be CLUSTER times
  as common as in the background;
* the value is an upper bound (Chernoff's bound for a Poisson count), not an exact probability;
* numbers inside one table are treated as independent, which they aren't quite. That's why the
  threshold is high, and why a flagged pair still has to be read.
"""
import json
import math
import os

CLUSTER = 10.0
_BG = None


def background():
    global _BG
    if _BG is None:
        with open(os.path.join(os.path.dirname(__file__), "background.json"), encoding="utf8") as f:
            _BG = json.load(f)
    return _BG


def shape(n):
    a, _, b = n.partition(".")
    return f"{len(a.lstrip('0'))}.{len(b)}"


def probability(n):
    """Chance that an average table holds the number n."""
    bg = background()
    c = bg["common"].get(n)
    if c is None:
        return bg["shape"].get(shape(n), bg["floor"])
    return c / bg["tables"]


def surprise(a, b):
    """a, b: the numbers of two tables. Returns (surprise, shared, expected)."""
    x, y = set(a), set(b)
    if len(y) < len(x):
        x, y = y, x
    size = background()["mean_size"]
    ranked = sorted((probability(n), n) for n in x)
    best = (0.0, len(x & y), 0.0)
    expected = 0.0
    shared = i = 0
    # Look at the rarest numbers first, then widen. Common numbers can only add noise.
    for limit in (1e-4, 1e-3, 1e-2, 1.0):
        while i < len(ranked) and ranked[i][0] <= limit:
            expected += min(1.0, CLUSTER * ranked[i][0] * len(y) / size)
            shared += ranked[i][1] in y
            i += 1
        if shared > expected > 0:
            s = shared * math.log10(shared / expected) - (shared - expected) / math.log(10)
            if s > best[0]:
                best = (s, shared, expected)
    return best
