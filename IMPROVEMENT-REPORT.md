# Improvement report: code for the top AI-related skills in AI-related job postings, from the rule of the paper

| | |
|---|---|
| Study | The human capital behind AI: Jobs and skills demand from online job postings |
| Authors | Lea Samek, Mariagrazia Squicciarini and Emile Cammeraat, 2021 |
| Version used | OECD Science, Technology and Industry Policy Paper No. 120, September 2021, https://doi.org/10.1787/2e278150-en |
| Census score before | 3 of 7: method described in detail with no materials; the job postings data are licensed and nothing is published |
| Census score after | 4 of 7: the code now exists; it cannot run on the authors' data, which a data vendor sells; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Opus 5.5 (search, code and tests; a second check by a new agent), under the census project's improvement protocol |
| Cost | 6.23 dollars at API list prices: 2.19 for the searches, the code and its checks and 4.04 for the second check and this repository |

## 1. Summary
The paper's first finding is that Python and machine learning are the skills most often asked for in AI-related job postings: in the United States in 2017-19, 321,958 and 302,190 postings (Table 5.1, page 26). The postings belong to a data vendor and the authors published no code. This improvement adds Python code, written from the paper and the companion paper it names, that flags AI-related postings in the vendor's files and builds Table 5.1; it was tested on made-up files only, so the new score means that the code exists and is tested, not that any number of the paper was reproduced.

## 2. What the authors published
The paper and nothing else. No code, no data, no keyword file. Places searched for materials published since the census score, on 28 December 2026: GitHub (two searches, by title and by authors with "skill bundles"), nothing; the DataCite index (which covers openICPSR, Harvard Dataverse, ICPSR, Zenodo, Dryad, Mendeley Data and figshare), nothing. The census intake of 12 December 2026 had searched GitHub, Zenodo, OSF, Harvard Dataverse and the web: nothing.

## 3. What was improved
The paper identifies AI skills and AI-related postings "as in Squicciarini and Nachtigall (2021), using a list of AI-related keywords of Baruffaldi et al. (2020)" (page 6). The companion, Squicciarini and Nachtigall (2021), states the rule: a posting is AI-related when it holds at least two AI keywords of two different groups, only one of which may be software (its pages 16, 17 and 27). Baruffaldi et al. (2020) print the keywords in Annex Table C.1. The census project improved the companion the same day (repository improve-1248); this improvement reuses its code for that step and adds the step that makes Table 5.1. Everything is in `improved/code/`.
- `keywords.py` and `clean.py` come from the improvement of the companion, unchanged except a line on their origin: they read Table C.1 from the OECD PDF (214 keywords in 168 cells, one group per cell) and clean skill names and keywords alike (abbreviations, text in parentheses, punctuation, plurals, British and American spelling).
- `flag.py` is the companion's counting module with one change: it returns the AI skills of each posting and the set of AI-related postings, instead of counts by year. Years 2012 to 2019 (page 6).
- `table51.py` makes Table 5.1: for each period (2013-15 and 2017-19), over the AI-related postings of that period, the number of postings that mention each AI-related skill, once per posting, ranked, top ten. A skill is a keyword that the posting's skill names hold (section 6). No weights (page 23).
- `run_all.py` runs the chain for one country and writes `table5_1.tsv` and a list of what each step dropped. `settings.json` holds every choice of section 6, each with its page.

## 4. How it was checked
All checks are in `improved/test/` and run by one command (`run_tests.py`); 13 of 13 passed, written to `improved/out/checks.txt`, and a run from a clean copy gave the same table, statistics and checks.
- Made-up files in the vendor's layout (yearly posting and skill files, tab-separated, blank dates and skills, repeated postings, a skill repeated in one posting, two vendor names for one keyword), 2012 to 2020, about 32 thousand postings, two random seeds. Each posting is planted from a known type: two AI skills of different groups or more; one AI skill and one software skill; two software skills only; two keywords of one group; one AI skill; none. The generator writes the true top ten from the planted types, not from the code's matcher. The code's table equals it in names, counts, order and number of AI-related postings, for both seeds, under the default and with the early period read as 2012-15.
- Six planted errors, each in a copy of the code or its settings, each caught: skills counted over all postings rather than AI-related ones; skill rows counted instead of postings; 2016 counted in the late period; the rule weakened to one keyword; the software limit removed; rows by the vendor's skill name rather than by keyword.
- The switch that counts keyword groups rather than keywords gives the same table on these files, where each planted keyword is alone in its group.
- Clear stops when the posting files or the PDF are missing.
No check compares a result with the paper: made-up data cannot.

A second check by a new agent wrote its own count from the paper, the companion and the note written before the code, with its own reading of Table C.1, and got the same table on the made-up files once it added a step it had missed (the companion's replacement of a stand-alone abbreviation such as "NLP" by its full form, Annex page 61). It found that the build's unit of the table, the vendor's skill name, rested on a statement that does not hold: the row names of Table 5.1 are the singular forms of Table C.1 keywords, and the paper calls them keywords (pages 27 and 30). The default is now one row per keyword, and the made-up files now hold two vendor names for one keyword, so that the two readings give different tables. On the made-up files of the build, the new default gave the same table as the old one. It also planted six errors of its own (a period one year short, the early period read as 2012-15, repeated postings kept, skill rows counted as postings, a second country's files in the input folder, two keywords of one cell letting a posting in): each changed the table or stopped the run. The code reads every file of the input folders, so files of one country only must be put there.

## 5. What it does not do
It does not reproduce any number of the paper: the postings are sold by Burning Glass Technologies (now Lightcast). It does not hold the UK BEIS list of AI software that the companion adds to Table C.1; that list is not printed. Python and Tensorflow, two rows of Table 5.1, are not Table C.1 keywords, so they appear only when the user supplies that list; machine learning and the other seven skills of the United States 2017-19 column are Table C.1 keywords. The software list also enters the flag itself: a posting with one keyword of Table C.1 and one software name is AI-related only when that name is on the list. It does not build the networks of skill pairs (Figures 5.1 to 5.4) or the tables by occupation, industry and place.

## 6. Choices the paper does not state
- The early period: 2013-15 (Table 5.1 header, page 16, endnote 3); page 24 says 2012-15, a switch.
- What counts as an AI-related skill: every skill of an AI-related posting that holds a keyword, software included, because Table 5.1 lists Python and Tensorflow. A switch leaves software out.
- The unit of the table: one row per keyword that the posting's skill names hold, shown by its most frequent skill name in the data, because the rows of Table 5.1 are singular keyword forms ("Robot", "Neural network", "Decision tree") and pages 27 and 30 call them keywords. Switches count keyword groups or the vendor's skill names.
- Ties ranked by name. Repeated posting identifiers counted once. Postings without a valid date, and skill rows of postings not in the posting files, are left out and counted in the run's statistics.
- The choices of the flag step (groups from the cells of Table C.1, the software limit, whole-word phrase match, cleaning rules) are those of the improvement of the companion, with their pages in `settings.json`.
All are in `improved/out/choices.tsv`.

## 7. How to get the data
- Baruffaldi et al. (2020), OECD STI Working Paper 2020/05, https://doi.org/10.1787/5f65ff7e-en: public and free. The OECD site refuses scripts; save the PDF through a browser as `baruffaldi2020.pdf`.
- The job postings: Burning Glass Technologies (now Lightcast), United States and United Kingdom, 2012 to 2019, under a licence from the vendor. Not obtained.
- The list of AI software and repositories of the UK Department for Business, Energy and Industrial Strategy, used by the companion: not printed; a user file `extra_keywords.tsv` (keyword, group, software). Not obtained.

## 8. How to run it
Python 3.11 with pandas 2.2 and PyMuPDF 1.27. From the folder `improved/`: `python3 code/run_all.py <inputs folder>`, with the PDF, the optional user files and `postings/` and `skills/` of one country in the inputs folder. Tests: `python3 test/run_tests.py <path to baruffaldi2020.pdf>` (about one minute).

## 9. Files
`improved/`: `code/` (the chain and its settings), `test/` (the made-up file generator and the tests), `out/` (checks and choices), `log/frozen.txt` (the note written before the code was run), `inputs/SOURCES.tsv` (where each input comes from), `README.md`.
