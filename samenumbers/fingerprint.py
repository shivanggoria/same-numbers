"""Turn a table into fingerprints: runs of four neighbouring numbers, along rows and down columns."""
import hashlib

from .numbers import informative

RUN = 4


def _sequences(rows):
    cells = [[informative(c) if any(ch.isdigit() for ch in c) else [] for c in r] for r in rows]
    for r in cells:
        yield [n for c in r for n in c]
    width = min(max((len(r) for r in cells), default=0), 40)
    for j in range(width):
        # A cell such as "12.41 ± 3.07" holds two numbers. Follow each of them down the column.
        for k in (0, 1):
            yield [r[j][k] for r in cells if len(r) > j and len(r[j]) > k]


def _dull(run):
    """Runs that many honest tables share: repeats, even steps, and small whole numbers."""
    if len(set(run)) < 3:
        return True
    v = [float(x) for x in run]
    d = v[1] - v[0]
    if abs((v[2] - v[1]) - d) < 1e-9 and abs((v[3] - v[2]) - d) < 1e-9:
        return True
    return not any("." in x for x in run) and (max(v) - min(v) < 30 or min(v) < 1000)


def fingerprints(rows, cap=4000):
    out = set()
    for seq in _sequences(rows):
        for i in range(len(seq) - RUN + 1):
            run = tuple(seq[i:i + RUN])
            if not _dull(run):
                out.add(int.from_bytes(hashlib.blake2b("|".join(run).encode(), digest_size=8).digest(), "big"))
                if len(out) >= cap:
                    return out
    return out
