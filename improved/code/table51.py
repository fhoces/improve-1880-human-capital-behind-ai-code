"""Table 5.1 of Samek, Squicciarini and Cammeraat (2021), page 26: the most common AI-related skills in AI-related postings,
by period, for one country. A skill counts once per posting ("individually considered skills ... mentioned in AI-related job
postings", pages 24 and 26). No weights (page 23).
"""
import sys

import pandas as pd

from clean import clean


def table51(year, ai_rows, ai_ids, kw, st):
    rows = ai_rows[ai_rows["job_id"].isin(ai_ids)].copy()
    if st["skill_counted"] == "non_software":
        soft = kw.groupby("group")["software"].max().to_dict()
        rows = rows[rows["groups"].map(lambda g: not all(soft[x] for x in g))]
    elif st["skill_counted"] != "keyword_match":
        sys.exit("STOP: skill_counted must be keyword_match or non_software")
    rows["year"] = rows["job_id"].map(year)
    if st["count_unit"] == "group":
        rows = rows.explode("groups").rename(columns={"groups": "unit"})
    elif st["count_unit"] == "skill":
        rows["unit"] = rows["clean"]
    elif st["count_unit"] == "keyword":
        # each keyword the cleaned skill name holds, matched as in the flag step (added at the second check, 28 Dec)
        kc = sorted({clean(k, st) for k in kw["keyword"]} - {""})
        if st["match"] == "phrase":
            hit = lambda c: [k for k in kc if f" {k} " in f" {c} "]
        else:
            hit = lambda c: [k for k in kc if k == c]
        rows["unit"] = rows["clean"].map(hit)
        rows = rows.explode("unit").dropna(subset=["unit"])
    else:
        sys.exit("STOP: count_unit must be keyword, skill or group")
    rows = rows.drop_duplicates(["job_id", "unit"])
    out, sizes = [], {}
    for name, key in (("early", "early_period"), ("late", "late_period")):
        lo, hi = st[key]
        per = f"{lo}-{hi}"
        r = rows[(rows["year"] >= lo) & (rows["year"] <= hi)]
        yy = year[year.index.isin(ai_ids)]
        n_ai = int(((yy >= lo) & (yy <= hi)).sum())
        sizes[per] = n_ai
        if r.empty:
            continue
        label = r.groupby("unit")["skill"].agg(lambda x: x.value_counts().sort_index().sort_values(ascending=False, kind="stable").index[0])
        cnt = r.groupby("unit")["job_id"].nunique().rename("postings").reset_index()
        cnt = cnt.sort_values(["postings", "unit"], ascending=[False, True], kind="stable").head(st["top_n"])
        cnt.insert(0, "rank", range(1, len(cnt) + 1))
        cnt.insert(0, "period", per)
        cnt["label"] = cnt["unit"].map(label)
        out.append(cnt)
    res = pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["period", "rank", "unit", "postings", "label"])
    return res[["period", "rank", "label", "unit", "postings"]], sizes
