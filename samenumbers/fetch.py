"""Fetch a small random sample of open-access articles, slowly.

Source: the PubMed Central article datasets, which the U.S. National Library of Medicine puts in a
public store so that programs can read them. Only articles in the open-access subset with a Creative
Commons licence are kept. Requests are paced, and when the store says "slow down", we do.
"""
import json
import os
import random
import re
import time
import urllib.error
import urllib.request

from .jats import parse

STORE = "https://pmc-oa-opendata.s3.amazonaws.com"
MAX_PER_SECOND = 5.0


class Store:
    def __init__(self, per_second=3.0):
        self.gap = 1.0 / min(max(per_second, 0.1), MAX_PER_SECOND)
        self.next = 0.0

    def get(self, path):
        for attempt in range(5):
            time.sleep(max(0.0, self.next - time.time()))
            self.next = time.time() + self.gap
            try:
                req = urllib.request.Request(STORE + path, headers={"User-Agent": "same-numbers/0.1"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code not in (429, 500, 503):
                    raise
                try:
                    wait = float(e.headers.get("Retry-After") or 0)
                except ValueError:
                    wait = 0
                time.sleep(min(max(wait, 5 * 2 ** attempt), 300))
            except urllib.error.URLError:
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("The store keeps asking us to wait. Try again later.")


def _open(meta):
    return bool(meta.get("is_pmc_openaccess")) and str(meta.get("license_code") or "").upper().startswith("CC")


def sample(n, folder, seed=None, per_second=3.0, say=print):
    """Keep n random open-access articles that have tables. Returns the parsed papers."""
    os.makedirs(folder, exist_ok=True)
    rnd, store, papers, seen, tried = random.Random(seed), Store(per_second), [], set(), 0
    while len(papers) < n and tried < 12 * n + 50:
        tried += 1
        start = rnd.choice([rnd.randrange(4_000_000, 10_000_000), rnd.randrange(10_000_000, 13_800_000)])
        listing = (store.get(f"/?list-type=2&delimiter=/&max-keys=1&start-after=PMC{start}") or b"").decode()
        m = re.search(r"<Prefix>(PMC\d+\.\d+)/</Prefix>", listing)
        if not m or m.group(1) in seen:
            continue
        key = m.group(1)
        seen.add(key)
        meta = json.loads(store.get(f"/{key}/{key}.json") or b"{}")
        if not _open(meta):
            continue
        xml = store.get(f"/{key}/{key}.xml")
        try:
            paper = parse(xml, key) if xml else None
        except Exception:
            continue
        if paper and paper["tables"]:
            with open(os.path.join(folder, key + ".xml"), "wb") as f:
                f.write(xml)
            papers.append(paper)
            if len(papers) % 10 == 0:
                say(f"  {len(papers)} of {n} papers")
    return papers


def load(folder):
    papers = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.endswith(".xml"):
            with open(path, "rb") as f:
                papers.append(parse(f.read(), name[:-4]))
        elif name.endswith(".csv"):
            import csv
            with open(path, newline="", encoding="utf8") as f:
                papers.append({"id": name[:-4], "title": name[:-4], "tables": [{"label": "", "caption": "", "rows": list(csv.reader(f))}]})
    return papers
