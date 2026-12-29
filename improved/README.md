# The human capital behind AI (Samek, Squicciarini and Cammeraat, 2021): code written from the paper

The report is in [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/run_all.py`: one command for the chain, `python3 code/run_all.py <inputs folder> [--out <folder>] [--settings <file>]`.
- `code/keywords.py`: reads Annex Table C.1 of Baruffaldi et al. (2020) from their PDF (one group per cell) and the user's software list.
- `code/clean.py`: cleans skill names and keywords alike (abbreviations, parentheses, plurals, spelling).
- `code/flag.py`: flags AI-related postings (two keywords of two different groups, at most one of them software).
- `code/table51.py`: Table 5.1, the most common AI-related skills in AI-related postings, by period.
- `code/settings.json`: every open choice, with its place in the paper or the companion.
- `test/make_fake.py` and `test/run_tests.py`: made-up files in the vendor's layout and the checks, with planted errors.
- `out/checks.txt` and `out/choices.tsv`: the checks as last run and the choices.
- `log/frozen.txt`: the note written before the code was run, with the lines added at the second check.
- `inputs/SOURCES.tsv`: where each input comes from.
