"""Read numbers out of table cells, and keep only those that carry information."""
import re

_NUM = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![A-Za-z\d.])\d+(?:[.·]\d+)?")
_CITATION = re.compile(r"\[[\d,;–\- ]+\]")


def informative(cell):
    """Return the numbers in a cell that are specific enough to recognise.

    Dropped: fewer than three digits (7, 0.05), round numbers (500, 1000), years (1900 to 2100)
    and reference marks like [12]. Each number comes back in one plain form, so 1,250.40 and
    1250.4 are the same.
    """
    if "[" in cell:
        cell = _CITATION.sub(" ", cell)
    out = []
    for m in _NUM.findall(cell):
        s = m.replace(",", "").replace("·", ".")
        digits = s.replace(".", "").lstrip("0")
        if len(digits) < 3 or len(s) > 12 or len(digits.rstrip("0")) < 2:
            continue
        if "." not in s:
            v = int(s)
            if 1900 <= v <= 2100 or v % 100 == 0:
                continue
        out.append(plain(s))
    return out


def plain(s):
    if "." in s:
        a, b = s.split(".")
        b = b.rstrip("0")
        a = a.lstrip("0") or "0"
        return a + "." + b if b else a
    return s.lstrip("0") or "0"


def table_numbers(rows):
    return [n for row in rows for cell in row for n in informative(cell)]
