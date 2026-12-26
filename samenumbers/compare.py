"""Compare every table with every other table, without looking at every pair."""
import re
from collections import Counter, defaultdict

from .chance import surprise
from .fingerprint import fingerprints
from .numbers import table_numbers

NOTICE = re.compile(r"correct|retract|erratum|corrigend|addend|expression|republish", re.I)


def compare(papers, min_runs=3, min_surprise=12.0, crowded=30):
    """papers: list of dicts with id, title, tables=[{label, caption, rows}], optional authors, type.

    Returns the pairs of papers whose best pair of tables shares at least min_runs fingerprints and
    is more surprising than min_surprise, the most surprising first.
    """
    where = defaultdict(list)
    for p, paper in enumerate(papers):
        for t, table in enumerate(paper["tables"]):
            for f in fingerprints(table["rows"]):
                where[f].append((p, t))
    pairs = defaultdict(Counter)
    for places in where.values():
        # A run that dozens of papers share is a constant or a reference table, not a match.
        if 1 < len({p for p, _ in places}) <= crowded:
            for i, (p, t) in enumerate(places):
                for q, u in places[i + 1:]:
                    if p != q:
                        pairs[(p, q)][(t, u)] += 1
    found = []
    for (p, q), tables in pairs.items():
        (t, u), runs = tables.most_common(1)[0]
        if runs < min_runs:
            continue
        A, B = papers[p], papers[q]
        a, b = table_numbers(A["tables"][t]["rows"]), table_numbers(B["tables"][u]["rows"])
        s, shared, expected = surprise(a, b)
        if s < min_surprise:
            continue
        found.append({
            "a": p, "b": q, "table_a": t, "table_b": u, "runs": runs,
            "surprise": round(s, 1), "shared": sorted(set(a) & set(b), key=float),
            "size_a": len(set(a)), "size_b": len(set(b)), "expected": expected,
            "ordinary": ordinary_reasons(A, B),
        })
    return sorted(found, key=lambda r: -r["surprise"])


def ordinary_reasons(a, b):
    """Common innocent reasons that can be seen from the outside."""
    why = []
    if set(a.get("authors") or []) & set(b.get("authors") or []):
        why.append("the papers share an author")
    if NOTICE.search((a.get("type") or "") + " " + a["title"][:40]) or NOTICE.search((b.get("type") or "") + " " + b["title"][:40]):
        why.append("one of them is a correction or a notice")
    d = set(a.get("sources") or []) & set(b.get("sources") or [])
    if d:
        why.append("both name the same public data source: " + ", ".join(sorted(d)))
    return why
