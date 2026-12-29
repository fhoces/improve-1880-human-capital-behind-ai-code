"""Flag of AI-related postings, from the vendor's posting and skill files of one country.

Taken from the public improvement of census row 1248 (Squicciarini and Nachtigall 2021, the companion that the paper names
for its AI-related jobs and AI skills), code/count.py, with one change: flag() returns the AI skill rows and the flagged
posting ids, which Table 5.1 of Samek, Squicciarini and Cammeraat (2021) needs. Rule: pages 16-17 and 27 of the companion.

Reading in chunks and the stop on a missing column follow the public build of row 349 of the census
(repository improve-349-demand-ai-skills-code, code/sample.py).
"""
import glob
import os
import sys
from collections import Counter
from itertools import combinations

import pandas as pd

from clean import abbreviation_map, clean


def _files(folder):
    fs = sorted(f for f in glob.glob(os.path.join(folder, "*")) if os.path.isfile(f) and not os.path.basename(f).startswith("."))
    if not fs:
        sys.exit("STOP: no file in " + folder)
    return fs


def _need_cols(f, sep, cols):
    head = pd.read_csv(f, sep=sep, nrows=0).columns
    miss = [c for c in cols if c not in head]
    if miss:
        sys.exit(f"STOP: {os.path.basename(f)} has no column {miss}; set the names of your delivery in code/settings.json")


def read_postings(folder, st, stats):
    jc, dc = st["posting_cols"]["job_id"], st["posting_cols"]["date"]
    parts = []
    for f in _files(folder):
        _need_cols(f, st["file_sep"], [jc, dc])
        for ch in pd.read_csv(f, sep=st["file_sep"], usecols=[jc, dc], dtype=str, chunksize=st["chunk_rows"]):
            parts.append(ch)
    p = pd.concat(parts, ignore_index=True).rename(columns={jc: "job_id", dc: "date"})
    stats["posting_rows"] = len(p)
    p = p[p["job_id"].notna()]
    dup = p["job_id"].duplicated()
    stats["repeated_posting_ids"] = int(dup.sum())
    if dup.any():
        if st["duplicate_ids"] == "stop":
            sys.exit(f"STOP: {int(dup.sum())} repeated posting ids")
        if st["duplicate_ids"] != "once":
            sys.exit("STOP: duplicate_ids must be once or stop")
        p = p[~dup]
    p["year"] = pd.to_datetime(p["date"], errors="coerce").dt.year
    stats["postings_without_valid_date"] = int(p["year"].isna().sum())
    p = p[p["year"].notna()]
    p["year"] = p["year"].astype(int)
    lo, hi = st["years"]
    stats["postings_outside_years"] = int(((p["year"] < lo) | (p["year"] > hi)).sum())
    p = p[(p["year"] >= lo) & (p["year"] <= hi)]
    return p.set_index("job_id")["year"]


def _skill_chunks(folder, st):
    jc, sc = st["skill_cols"]["job_id"], st["skill_cols"]["skill"]
    for f in _files(folder):
        _need_cols(f, st["file_sep"], [jc, sc])
        for ch in pd.read_csv(f, sep=st["file_sep"], usecols=[jc, sc], dtype=str, chunksize=st["chunk_rows"]):
            yield ch.dropna().rename(columns={jc: "job_id", sc: "skill"})


def skill_names(folder, st):
    """First pass: every raw skill name and its number of rows."""
    names, rows = Counter(), 0
    for ch in _skill_chunks(folder, st):
        rows += len(ch)
        names.update(ch["skill"].value_counts().to_dict())
    return names, rows


def ai_skill_rows(folder, st, ai_names):
    """Second pass: only the rows whose name holds an AI keyword."""
    parts = [ch[ch["skill"].isin(ai_names)] for ch in _skill_chunks(folder, st)]
    return pd.concat(parts, ignore_index=True)


def match_table(names, kw, st, amap):
    """raw skill name -> cleaned name and the set of groups whose keywords it holds."""
    kc = kw.assign(k=kw["keyword"].map(lambda x: clean(x, st, amap)))
    kc = kc[kc["k"] != ""]
    pairs = list(zip(kc["k"], kc["group"]))
    out = {}
    for raw in names:
        c = clean(raw, st, amap)
        if st["match"] == "phrase":
            padded = f" {c} "
            g = {grp for k, grp in pairs if f" {k} " in padded}
        elif st["match"] == "exact":
            g = {grp for k, grp in pairs if k == c}
        else:
            sys.exit("STOP: match must be phrase or exact")
        out[raw] = (c, frozenset(g))
    return out


def is_ai(skill_groups, soft, st):
    """skill_groups: list of group sets, one per distinct cleaned skill of a posting."""
    cap = st["software_cap"]

    def ok(g1, g2):
        return g1 != g2 and (cap is None or (soft[g1] + soft[g2]) <= cap)

    if st["two_distinct_skills"]:
        for a, b in combinations(skill_groups, 2):
            if any(ok(g1, g2) for g1 in a for g2 in b):
                return True
        return False
    u = sorted(set().union(*skill_groups))
    return any(ok(g1, g2) for g1, g2 in combinations(u, 2))


def flag(inputs, st, kw):
    """Returns year (posting id -> year), ai_rows (one row per posting and cleaned AI skill: job_id, skill, clean, groups),
    the set of AI-related posting ids, and run statistics."""
    stats = {}
    year = read_postings(os.path.join(inputs, st["postings_dir"]), st, stats)
    sdir = os.path.join(inputs, st["skills_dir"])
    names, nrows = skill_names(sdir, st)
    user_pairs = {}
    ab = os.path.join(inputs, st["abbreviations"])
    if os.path.isfile(ab):
        t = pd.read_csv(ab, sep="\t", dtype=str).dropna()
        user_pairs = dict(zip(t["abbreviation"], t["full"]))
    amap, conflicts = abbreviation_map(names if st["abbreviations_from_data"] else {}, user_pairs)
    kw_names = Counter(kw["keyword"].tolist())
    amap_kw, _ = abbreviation_map(kw_names)
    for a, f in amap_kw.items():
        amap.setdefault(a, f)
    stats.update({"abbreviations_mapped": len(amap), "abbreviation_conflicts": conflicts, "skill_rows": nrows,
                  "distinct_skill_names": len(names)})
    mt = match_table(names, kw, st, amap)
    sk = ai_skill_rows(sdir, st, {r for r, v in mt.items() if v[1]})
    sk["clean"] = sk["skill"].map(lambda r: mt[r][0])
    sk["groups"] = sk["skill"].map(lambda r: mt[r][1])
    orphan = ~sk["job_id"].isin(year.index)
    stats["ai_skill_rows_without_posting"] = int(orphan.sum())
    sk = sk[~orphan]
    stats["ai_skill_rows_before_dedup"] = len(sk)
    ai_rows = sk[sk["groups"].map(len) > 0].drop_duplicates(["job_id", "clean"])
    stats["ai_skill_rows"] = len(ai_rows)
    soft = kw.groupby("group")["software"].max().to_dict()
    flags = {}
    for jid, g in ai_rows.groupby("job_id")["groups"]:
        flags[jid] = is_ai(list(g), soft, st)
    ai_ids = {j for j, v in flags.items() if v}
    stats["postings_one_keyword_or_more"] = len(flags)
    stats["ai_related_postings"] = len(ai_ids)
    return year, ai_rows, ai_ids, stats
