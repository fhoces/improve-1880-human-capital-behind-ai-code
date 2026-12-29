"""Taken unchanged from the public improvement of census row 1248 (Squicciarini and Nachtigall 2021), code/keywords.py.

The keyword list: Table C.1 of Baruffaldi et al. (2020), read from their PDF (one group per cell), plus the user's file.

    python3 code/keywords.py <baruffaldi2020.pdf>     prints the number of keywords and groups read (no list is printed)
"""
import os
import sys

import pandas as pd


def read_c1(pdf, pages, title):
    """keyword, group, italic, software=0. Stops when the table is not where settings.json says."""
    try:
        import fitz
    except ImportError:
        sys.exit("STOP: PyMuPDF is needed (pip install pymupdf)")
    if not os.path.isfile(pdf):
        sys.exit(f"STOP: no file {pdf}. Download Baruffaldi et al. (2020), https://doi.org/10.1787/5f65ff7e-en, and save it under that name")
    doc = fitz.open(pdf)
    if title not in doc[pages[0] - 1].get_text():
        sys.exit(f"STOP: '{title}' is not on page {pages[0]} of {pdf}; check c1_pages in settings.json")
    rows = []
    for p in pages:
        page = doc[p - 1]
        tabs = page.find_tables().tables
        if len(tabs) != 1:
            sys.exit(f"STOP: expected one table on page {p}, found {len(tabs)}")
        t = tabs[0]
        spans = [s for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for s in ln["spans"]]
        for r, row in enumerate(t.rows):
            for c, box in enumerate(row.cells):
                if box is None:
                    continue
                gid = f"c1-p{p}-r{r:02d}-c{c}"
                x0, y0, x1, y1 = box
                lines = {}
                for s in spans:
                    sx0, sy0, sx1, sy1 = s["bbox"]
                    if sx0 >= x0 - 1 and sx1 <= x1 + 1 and sy0 >= y0 - 1 and sy1 <= y1 + 1 and s["text"].strip():
                        key = round((sy0 + sy1) / 2)
                        it = bool(s["flags"] & 2) or "Italic" in s["font"]
                        prev = lines.get(key, ("", True))
                        lines[key] = ((prev[0] + s["text"]).strip(), prev[1] and it)
                for _, (txt, it) in sorted(lines.items()):
                    rows.append((" ".join(txt.split()), gid, int(it), 0))
    kw = pd.DataFrame(rows, columns=["keyword", "group", "italic", "software"])
    if kw.empty:
        sys.exit("STOP: no keyword read from Table C.1")
    return kw


def load_keywords(inputs, st):
    kw = read_c1(os.path.join(inputs, st["keywords_pdf"]), st["c1_pages"], st["c1_title"])
    if st["italic_keywords"] == "drop":
        kw = kw[kw["italic"] == 0]
    if st["groups_from"] == "each_keyword":
        kw["group"] = kw["keyword"]
    elif st["groups_from"] != "c1_cells":
        sys.exit("STOP: groups_from must be c1_cells or each_keyword")
    extra_path = os.path.join(inputs, st["extra_keywords"])
    note = "no extra keyword file: Table C.1 keywords only (the BEIS software list is missing)"
    if os.path.isfile(extra_path):
        ex = pd.read_csv(extra_path, sep="\t", dtype=str).fillna("")
        miss = {"keyword", "group", "software"} - set(ex.columns)
        if miss:
            sys.exit(f"STOP: {st['extra_keywords']} lacks columns {sorted(miss)}")
        ex["software"] = pd.to_numeric(ex["software"], errors="coerce")
        if ex["software"].isna().any() or ex["keyword"].eq("").any() or ex["group"].eq("").any():
            sys.exit(f"STOP: {st['extra_keywords']} has a blank keyword or group, or a software value other than 0 or 1")
        ex["group"] = "x-" + ex["group"]
        ex["italic"] = 0
        kw = pd.concat([kw, ex[["keyword", "group", "italic", "software"]]], ignore_index=True)
        note = f"extra keyword file: {len(ex)} keywords in {ex['group'].nunique()} groups"
    soft = kw.groupby("group")["software"].max()
    kw["software"] = kw["group"].map(soft).astype(int)
    return kw, note


if __name__ == "__main__":
    k = read_c1(sys.argv[1], [66, 67], "Annex Table C.1. List of AI-related keywords")
    print(f"{len(k)} keywords in {k['group'].nunique()} groups; {int(k['italic'].sum())} in italics")
