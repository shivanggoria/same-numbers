"""How often does the search find a copy, and how often does it cry wolf?

    python examples/benchmark.py FOLDER_WITH_ARTICLES [tables]

Takes real tables, makes edited copies, hides each copy in an invented paper and searches. It then
scrambles all numbers and searches again: whatever turns up there is chance.
"""
import random
import re
import sys
from collections import defaultdict

sys.path.insert(0, ".")
from samenumbers.chance import shape  # noqa: E402
from samenumbers.compare import compare  # noqa: E402
from samenumbers.numbers import informative, table_numbers  # noqa: E402

NUM = re.compile(r"\d+(?:\.\d+)?")


def edit_numbers(rows, share, rnd):
    """Change the last digit of a share of the numbers."""
    def one(m):
        s = m.group()
        if rnd.random() >= share or len(s.replace(".", "")) < 3:
            return s
        return s[:-1] + rnd.choice([d for d in "123456789" if d != s[-1]])
    return [[NUM.sub(one, c) for c in r] for r in rows]


def shuffle_rows(rows, rnd):
    body = rows[1:]
    rnd.shuffle(body)
    return rows[:1] + body


def shuffle_columns(rows, rnd):
    w = max(len(r) for r in rows)
    order = list(range(1, w))
    rnd.shuffle(order)
    return [r[:1] + [r[j] for j in order if j < len(r)] for r in rows]


def drop_digit(rows):
    def one(m):
        s = m.group()
        return f"{float(s):.{len(s.split('.')[1]) - 1}f}" if "." in s and len(s.split(".")[1]) > 1 else s
    return [[NUM.sub(one, c) for c in r] for r in rows]


def double(rows):
    def one(m):
        s = m.group()
        return f"{2 * float(s):.{len(s.split('.')[1]) if '.' in s else 0}f}"
    return [[NUM.sub(one, c) for c in r] for r in rows]


EDITS = [
    ("Copied as it is", lambda r, q: r),
    ("Rows in another order", shuffle_rows),
    ("Columns in another order", shuffle_columns),
    ("1 number in 10 changed", lambda r, q: edit_numbers(r, .10, q)),
    ("1 number in 4 changed", lambda r, q: edit_numbers(r, .25, q)),
    ("Only half of the rows kept", lambda r, q: r[:max(2, len(r) // 2)]),
    ("1 number in 2 changed", lambda r, q: edit_numbers(r, .50, q)),
    ("Rows and columns both shuffled", lambda r, q: shuffle_rows(shuffle_columns(r, q), q)),
    ("Rounded by one digit", lambda r, q: drop_digit(r)),
    ("Every number doubled", lambda r, q: double(r)),
]


def recall(papers, n, seed=1):
    rnd = random.Random(seed)
    pool = [(p, t) for p, x in enumerate(papers) for t, tb in enumerate(x["tables"]) if len(set(table_numbers(tb["rows"]))) >= 20]
    chosen = rnd.sample(pool, min(n, len(pool)))
    for name, f in EDITS:
        hit = 0
        for p, t in chosen:
            src = papers[p]["tables"][t]
            two = [{"title": "", "tables": [src]}, {"title": "", "tables": [{"rows": f([list(r) for r in src["rows"]], rnd)}]}]
            hit += bool(compare(two))
        yield name, hit, len(chosen)


def scrambled(papers, seed=2):
    """Swap every number for another one of the same shape, drawn from all tables."""
    rnd, bag = random.Random(seed), defaultdict(list)
    for x in papers:
        for t in x["tables"]:
            for n in table_numbers(t["rows"]):
                bag[shape(n)].append(n)
    out = []
    for x in papers:
        ts = []
        for t in x["tables"]:
            rows = [[" ".join(rnd.choice(bag[shape(n)]) for n in informative(c)) for c in r] for r in t["rows"]]
            ts.append({"rows": rows})
        out.append({"title": "", "tables": ts})
    return out


if __name__ == "__main__":
    from samenumbers.fetch import load
    P = load(sys.argv[1])
    print(len(P), "papers,", sum(len(p["tables"]) for p in P), "tables")
    for name, hit, n in recall(P, int(sys.argv[2]) if len(sys.argv) > 2 else 300):
        print(f"{name:32s} found {hit} of {n}")
    print("Found among scrambled tables:", len(compare(scrambled(P))))
