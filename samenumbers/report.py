"""Write the matches to one HTML page, side by side, with the shared numbers marked."""
import html
import re

from .numbers import informative

CSS = """
:root{color-scheme:light dark}body{font:16px/1.55 system-ui,sans-serif;max-width:1100px;margin:0 auto;padding:28px 18px;
background:light-dark(#fffdf6,#15140f);color:light-dark(#17140a,#f3efe0)}h1{font-size:30px;margin:0 0 6px}h2{font-size:19px;margin:44px 0 4px}
.pair{display:grid;gap:20px}@media(min-width:860px){.pair{grid-template-columns:1fr 1fr}}.t{overflow-x:auto}
table{border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}td{padding:4px 9px;border-bottom:1px solid light-dark(#ddd6c0,#3a372c)}
mark{background:#ffd43b;color:#17140a;border-radius:3px;padding:0 3px}.note{border-left:4px solid #ffd43b;padding:2px 0 2px 14px}
"""

NOTE = """Papers print the same numbers for many ordinary reasons: the same team
writing twice about one study, a public data set, a standard reference table, a correction, or a mix-up while the journal
or the library was preparing the page. Read both papers, check the publisher's own PDF, and ask before you conclude anything."""


def _cell(text, shared):
    def one(m):
        got = informative(m.group())
        s = html.escape(m.group())
        return f"<mark>{s}</mark>" if got and got[0] in shared else s
    out, last = [], 0
    for m in re.finditer(r"\d[\d,]*(?:[.·]\d+)?", text):
        out += [html.escape(text[last:m.start()]), one(m)]
        last = m.end()
    return "".join(out) + html.escape(text[last:])


def _table(paper, t, shared):
    x = paper["tables"][t]
    rows = "".join("<tr>" + "".join(f"<td>{_cell(c, shared)}</td>" for c in r) + "</tr>" for r in x["rows"][:60])
    doi = f' <a href="https://doi.org/{html.escape(paper["doi"])}">open</a>' if paper.get("doi") else ""
    return (f'<div class="t"><b>{html.escape(paper["title"])}</b>{doi}<br><small>{html.escape(x.get("label", ""))} '
            f'{html.escape(x.get("caption", ""))}</small><table>{rows}</table></div>')


def write(path, papers, found, tables):
    parts = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>same-numbers</title><style>{CSS}</style>",
             f"<h1>{len(found)} pair{'s' if len(found) != 1 else ''} to look at</h1><p>{len(papers):,} papers, {tables:,} tables.</p><p class=note>{NOTE}</p>"]
    for i, f in enumerate(found, 1):
        shared = set(f["shared"])
        why = "Seen from the outside: " + "; ".join(f["ordinary"]) + "." if f["ordinary"] else "No ordinary reason can be seen from the outside."
        parts.append(f"<h2>{i}. {len(shared)} numbers in common</h2><p>Surprise {f['surprise']}. Chance would give about {f['expected']:.2g} of them. {why}</p>"
                     f"<div class=pair>{_table(papers[f['a']], f['table_a'], shared)}{_table(papers[f['b']], f['table_b'], shared)}</div>")
    with open(path, "w", encoding="utf8") as out:
        out.write("\n".join(parts))
