# same-numbers

Two scientific papers sometimes print the same table of numbers. This tool compares the tables in many papers, shows the pairs that match, and estimates whether chance could explain it.

```
python3 -m samenumbers demo
```

Python 3.9 or newer. No other packages, account or key needed. The demo uses twelve invented tables and finds the one pair that was planted. Open `report.html` to see it side by side.

![Two invented tables with their shared numbers marked](docs/fingerprint.webp)

Read the article: https://shivanggoria.vercel.app/same-numbers/ · Try it in the browser: https://shivanggoria.vercel.app/same-numbers/app/

## Try it on real papers

```
python3 -m samenumbers run --papers 40
```

This fetches 40 random open-access articles from the [PubMed Central article datasets](https://registry.opendata.aws/ncbi-pmc), compares all their tables and writes `report.html`. It takes about a minute, because the pace is slow on purpose. The normal result is that nothing is found.

Your own tables, as CSV files or JATS XML in one folder:

```
python3 -m samenumbers compare my_folder
```

## How it works

1. **Numbers.** Keep those with three digits or more. Drop round numbers, years and reference marks.
2. **Fingerprints.** Every run of four neighbouring numbers, along rows and down columns, becomes one fingerprint. Headings don't matter.
3. **Lookup.** An index finds the tables that share at least three fingerprints. No pair is compared directly.
4. **Chance.** `background.json` holds how common each number is in 84,048 tables from open-access papers. From that comes the number of shared values expected by chance. The *surprise* compares it with what is there, in powers of ten. The default threshold is 12, so by this estimate chance would produce the match less than once in 10^12 tries.
5. **Ordinary reasons.** The report says when two papers share an author, name the same public data source, or when one is a correction.

`samenumbers/shares.py` holds a second search, for tables of counts that repeat at another size. A single match there is often chance, so look for several.

## What it finds and what it misses

2,000 real tables were copied, edited and hidden. Share of the copies found:

| Edit | Found |
|---|---|
| Copied as it is | 96% |
| Columns in another order | 91% |
| 1 number in 10 changed | 91% |
| Rows in another order | 76% |
| 1 number in 4 changed | 71% |
| Only half of the rows kept | 52% |
| Rounded by one digit | 36% |
| 1 number in 2 changed | 28% |
| Rows and columns both shuffled | 26% |
| Every number doubled | 0% |

Among 30,000 random papers with 101,916 tables, it raised six pairs. Five shared an author and one shared a public test data set. With all numbers scrambled, it raised none.

Run the same benchmark on your own sample:

```
python3 examples/benchmark.py articles
```

## Before you use a match

A match doesn't show why two tables agree. Shared data, corrections and mix-ups in production are common reasons. Read both papers, check the publisher's PDF, look for a correction, then ask the authors or the editor. Please don't publish raw output as a list of suspects.

The surprise is an estimate. It treats the numbers in a table as independent, which they aren't quite, and makes up for it with a factor of ten and a high threshold.

## Download limits

The fetcher only keeps articles in the open-access subset with a Creative Commons licence. It makes three requests a second, never more than five, and waits when the store asks it to. For a large study, use the bulk download that the library offers instead of raising the limit.

## Related work

- [ReviewerZero](https://www.reviewerzero.ai/blog/detecting-table-duplication): a commercial service that compares tables across millions of papers
- [copy-paste-detective](https://github.com/markusenglund/copy-paste-detective): repeated blocks inside research spreadsheets
- [Sloth](https://ceur-ws.org/Vol-3741/paper24.pdf): the largest overlap between two tables
- [statcheck](https://pmc.ncbi.nlm.nih.gov/articles/PMC5101263/) and [GRIM](https://peerj.com/preprints/2064): checks of a paper against itself

## Tests

```
python3 -m unittest discover -s tests
```

## Credit

Shivang Goria. Assisted by AI. MIT licence.

More projects: [shivanggoria.vercel.app](https://shivanggoria.vercel.app/)

The articles come from the PubMed Central article datasets of the U.S. National Library of Medicine, which hasn't endorsed this work. No article text or table is included here, only totals.
