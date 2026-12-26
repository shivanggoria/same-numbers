"""Read the tables out of an article in JATS XML, the format of the open-access library."""
import re
import unicodedata
import xml.etree.ElementTree as ET

SOURCES = ["NHANES", "SEER", "UK Biobank", "MIMIC", "Global Burden", "TCGA", "GTEx", "World Bank", "Cochrane"]


def _name(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def _find(el, name):
    return next((e for e in el.iter() if _name(e) == name), None)


def _text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _key(surname, given):
    s = unicodedata.normalize("NFKD", surname + " " + given[:1]).encode("ascii", "ignore").decode().lower()
    return re.sub("[^a-z ]", "", s)


def parse(xml, paper_id):
    root = ET.fromstring(xml)
    front = _find(root, "front")
    front = root if front is None else front
    authors = []
    group = _find(front, "contrib-group")
    if group is not None:
        for n in group.iter():
            if _name(n) == "name":
                authors.append(_key(_text(_find(n, "surname")), _text(_find(n, "given-names"))))
    tables = []
    for wrap in root.iter():
        if _name(wrap) != "table-wrap":
            continue
        rows = [[_text(c) for c in tr if _name(c) in ("td", "th")] for tr in wrap.iter() if _name(tr) == "tr"]
        if sum(len(r) for r in rows) >= 8:
            tables.append({"label": _text(_find(wrap, "label")), "caption": _text(_find(wrap, "caption"))[:300], "rows": rows})
    doi = next((_text(e) for e in front.iter() if _name(e) == "article-id" and e.get("pub-id-type") == "doi"), "")
    whole = xml.decode("utf8", "replace") if isinstance(xml, bytes) else xml
    return {"id": paper_id, "title": _text(_find(front, "article-title")), "doi": doi,
            "type": root.get("article-type") or "", "authors": authors,
            "sources": [s for s in SOURCES if s in whole], "tables": tables}
