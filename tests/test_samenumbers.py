import io
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

from samenumbers import fetch
from samenumbers.chance import surprise
from samenumbers.cli import main
from samenumbers.compare import compare
from samenumbers.fingerprint import fingerprints
from samenumbers.jats import parse
from samenumbers.numbers import informative, table_numbers

T = [["", "a", "b", "c", "d"], ["x", "12.41", "13.07", "9.83", "17.76"], ["y", "318.2", "402.6", "377.9", "291.5"],
     ["z", "0.1834", "0.2219", "0.3071", "0.4482"], ["w", "55.13", "61.92", "48.37", "70.64"]]
U = [["", "a", "b", "c", "d"], ["x", "12.44", "13.01", "9.88", "17.71"], ["y", "318.7", "402.1", "377.3", "291.9"],
     ["z", "0.1839", "0.2212", "0.3079", "0.4481"], ["w", "55.19", "61.97", "48.32", "70.61"]]


def paper(rows, **k):
    return dict({"id": "p", "title": "t", "tables": [{"label": "", "caption": "", "rows": rows}]}, **k)
from samenumbers.shares import compare_shares, same_shares


class Numbers(unittest.TestCase):
    def test_keeps_only_specific_numbers(self):
        self.assertEqual(informative("7 of 500 in 2021 [101,102], 0.05"), [])
        self.assertEqual(informative("12.41 ± 3.07"), ["12.41", "3.07"])

    def test_one_plain_form(self):
        self.assertEqual(informative("1,250.40"), informative("1250.4"))


class Search(unittest.TestCase):
    def test_finds_a_copy_with_other_headings(self):
        copy = [["", "k", "l", "m", "n"]] + [["other"] + r[1:] for r in T[1:]]
        got = compare([paper(T), paper(copy), paper(U)])
        self.assertEqual([(g["a"], g["b"]) for g in got], [(0, 1)])
        self.assertGreater(got[0]["surprise"], 12)

    def test_similar_is_not_the_same(self):
        self.assertEqual(compare([paper(T), paper(U)]), [])

    def test_names_ordinary_reasons(self):
        got = compare([paper(T, authors=["doe j"]), paper(T, authors=["doe j", "roe r"], type="correction")])
        self.assertEqual(len(got[0]["ordinary"]), 2)

    def test_common_numbers_surprise_less_than_rare_ones(self):
        common, rare = ["1.01", "1.02", "1.03", "1.04", "12.5"], ["318.27", "402.61", "0.18343", "61.928", "7.7713"]
        self.assertLess(surprise(common, common)[0], surprise(rare, rare)[0])

    def test_steps_and_repeats_leave_no_fingerprint(self):
        self.assertEqual(fingerprints([["x", "12.5", "13.5", "14.5", "15.5"], ["y", "3.14", "3.14", "3.14", "3.14"]]), set())


class Shares(unittest.TestCase):
    def test_same_split_at_twice_the_size(self):
        def paper(rows):
            return {"tables": [{"rows": [["row", "x", "y"]] + rows}]}
        a = [["a", "46", "61"], ["b", "71", "44"], ["c", "38", "39"], ["d", "25", "68"]]
        b = [[n, str(2 * int(x)), str(2 * int(y))] for n, x, y in a]
        c = [["a", "90", "31"], ["b", "44", "52"], ["c", "37", "66"], ["d", "58", "47"]]
        self.assertEqual(list(compare_shares([paper(a), paper(b), paper(c)])), [(0, 1)])

    def test_rounding_is_allowed_for(self):
        self.assertTrue(same_shares((46, 71, 38, 25), (69, 106, 57, 38)))
        self.assertFalse(same_shares((46, 71, 38, 25), (74, 101, 57, 38)))


XML = b"""<article article-type="research-article" xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta><article-id pub-id-type="doi">10.0/invented</article-id>
<title-group><article-title>Invented <italic>title</italic></article-title></title-group><contrib-group><contrib><name><surname>D\xc3\xb6e</surname><given-names>Jane</given-names></name></contrib></contrib-group>
</article-meta></front><body><table-wrap><label>Table 1</label><caption><p>Made up</p></caption><table><tr><th>a</th><th>b</th><th>c</th><th>d</th></tr><tr><td>12.41</td><td>13.07</td><td>9.83</td><td>17.76</td></tr></table></table-wrap></body></article>"""


class Library(unittest.TestCase):
    def test_reads_an_article(self):
        p = parse(XML, "X1")
        self.assertEqual((p["title"], p["doi"], p["authors"]), ("Invented title", "10.0/invented", ["doe j"]))
        self.assertEqual(table_numbers(p["tables"][0]["rows"]), ["12.41", "13.07", "9.83", "17.76"])

    def test_only_open_licences(self):
        self.assertTrue(fetch._open({"is_pmc_openaccess": True, "license_code": "CC BY"}))
        self.assertFalse(fetch._open({"is_pmc_openaccess": True, "license_code": "TDM"}))
        self.assertFalse(fetch._open({"is_pmc_openaccess": False, "license_code": "CC BY"}))

    def test_waits_when_told_to(self):
        waits, answers = [], [urllib.error.HTTPError("u", 429, "slow", {"Retry-After": "40"}, None), io.BytesIO(b"ok")]

        def answer(*a, **k):
            x = answers.pop(0)
            if isinstance(x, Exception):
                raise x
            return x
        with mock.patch("urllib.request.urlopen", answer), mock.patch("time.sleep", waits.append):
            self.assertEqual(fetch.Store().get("/x"), b"ok")
        self.assertGreaterEqual(max(waits), 40)

    def test_never_faster_than_the_limit(self):
        self.assertEqual(fetch.Store(per_second=500).gap, 1 / fetch.MAX_PER_SECOND)


class Demo(unittest.TestCase):
    def test_demo_finds_the_planted_pair_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()) as said:
            main(["demo", "--out", os.path.join(d, "r.html")])
            with open(os.path.join(d, "r.html"), encoding="utf8") as f:
                page = f.read()
        self.assertIn("1 pair(s)", said.getvalue())
        self.assertIn("bakeries", page)
        self.assertIn("<mark>", page)


if __name__ == "__main__":
    unittest.main()
