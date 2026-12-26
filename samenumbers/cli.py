import argparse
import os
import random

from . import __version__
from .compare import compare
from .fetch import MAX_PER_SECOND, load, sample
from .report import write

HERE = os.path.dirname(os.path.abspath(__file__))


def show(papers, out, surprise):
    tables = sum(len(p["tables"]) for p in papers)
    found = compare(papers, min_surprise=surprise)
    print(f"{len(papers):,} papers, {tables:,} tables, {len(found)} pair(s) to look at.")
    for f in found:
        a, b = papers[f["a"]], papers[f["b"]]
        print(f"\n  {a['title'][:90]}\n  {b['title'][:90]}")
        print(f"  {len(f['shared'])} numbers in common, surprise {f['surprise']}" + ("" if not f["ordinary"] else "\n  " + "; ".join(f["ordinary"])))
    if not found:
        print("That's the normal result. Most papers share nothing with each other.")
    write(out, papers, found, tables)
    print(f"\nSide by side in {out}. Read both papers before you draw a conclusion.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="samenumbers", description="Find tables in different papers that print the same numbers.")
    p.add_argument("--version", action="version", version=__version__)
    s = p.add_subparsers(dest="command", required=True)
    d = s.add_parser("demo", help="twelve invented tables, no internet needed")
    r = s.add_parser("run", help="fetch a small random sample of open-access papers and compare them")
    r.add_argument("--papers", type=int, default=40)
    r.add_argument("--seed", type=int, help="repeat the same sample")
    r.add_argument("--rate", type=float, default=3.0, help=f"requests a second, at most {MAX_PER_SECOND:g}")
    r.add_argument("--folder", default="articles")
    c = s.add_parser("compare", help="compare a folder of article XML files or CSV tables that you already have")
    c.add_argument("folder")
    for q in (d, r, c):
        q.add_argument("--out", default="report.html")
        q.add_argument("--surprise", type=float, default=12.0, help="how unlikely a match must be, in powers of ten")
    a = p.parse_args(argv)
    if a.command == "demo":
        papers = load(os.path.join(HERE, "demo"))
        for x in papers:
            x["title"] = x["title"].replace("-", " ").capitalize() + " (invented)"
    elif a.command == "run":
        seed = a.seed if a.seed is not None else random.randrange(10 ** 6)
        print(f"Fetching {a.papers} random open-access papers, sample {seed}. The pace is slow on purpose.")
        papers = sample(a.papers, a.folder, seed, a.rate)
    else:
        papers = load(a.folder)
    show(papers, a.out, a.surprise)
    return 0
