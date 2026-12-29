"""Made-up files in the layout of the vendor's delivery, for testing. Never real data, and no count of the paper.

    python3 test/make_fake.py <baruffaldi2020.pdf> <out folder> [--seed 1880]

Writes <out>/postings/Main_<year>.txt and <out>/skills/Skills_<year>.txt (tab-separated, one skill per row, blanks where the
vendor leaves them), <out>/extra_keywords.tsv (made-up stand-ins for the unprinted software list), a link to the PDF, and
<out>/truth.json: for each period, the number of AI-related postings that hold each planted AI skill. The truth follows from the
type each posting was planted with, not from the code's matcher.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code"))
from keywords import read_c1  # noqa: E402

YEARS = list(range(2012, 2021))  # 2016 and 2020 are planted too: the code must leave them out
GROWTH = {2012: 0.5, 2013: 0.6, 2014: 0.7, 2015: 0.8, 2016: 1.0, 2017: 1.3, 2018: 1.7, 2019: 2.0, 2020: 2.0}
# canonical name: (keyword of Table C.1 it must equal after a simple normalisation, raw names the vendor may use, weight)
AI = {
    "machine learning": ("machine learning", ["Machine Learning", "Machine Learning Algorithms"], 30),  # second name: tells keyword from skill name (second check)
    "artificial intelligence": ("artificial intelligence", ["Artificial Intelligence"], 14),
    "data mining": ("data mining", ["Data Mining"], 11),
    "natural language processing": ("natural language processing", ["Natural Language Processing (NLP)", "NLP"], 9),
    "mapreduce": ("mapreduce", ["MapReduce"], 7.5),
    "deep learning": ("deep learning", ["Deep Learning"], 6.2),
    "robot": ("robot", ["Robot"], 5),
    "cluster analysis": ("cluster analysis", ["Cluster Analysis"], 4),
    "neural network": ("neural network", ["Neural Networks", "Neural Network"], 3.2),
    "computer vision": ("computer vision", ["Computer Vision"], 2.5),
    "image processing": ("image processing", ["Image Processing"], 1.8),
    "decision tree": ("decision tree", ["Decision Trees"], 1.2),
}
SOFT = {"python": (["Python"], "S-python", 35), "tensorflow": (["TensorFlow"], "S-tensorflow", 5.5), "pyflux": (["Pyflux"], "S-pyflux", 1)}
SAME_GROUP = ["Fuzzy Logic", "Fuzzy C"]
OTHER = ["Communication Skills", "SQL", "Java", "Microsoft Excel", "Project Management", "Teamwork / Collaboration", "Statistics",
         "Data Analysis", "Problem Solving", "Linux", "Writing", "Machine Operation", "Customer Service", "Budgeting", "Research"]


def gnorm(x):
    x = re.sub(r"\([^)]*\)", " ", x.lower())
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) else w
                    for w in re.sub(r"[^a-z0-9]+", " ", x).split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=1880)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    c1 = read_c1(a.pdf, [66, 67], "Annex Table C.1. List of AI-related keywords")
    c1["n"] = c1["keyword"].map(gnorm)
    grp = dict(zip(c1["n"], c1["group"]))
    for canon, (k, _, _) in AI.items():
        if k not in grp:
            sys.exit(f"generator: {k} is not a Table C.1 keyword")
    if len({grp[k] for k, _, _ in AI.values()}) != len(AI):
        sys.exit("generator: two planted AI skills share a cell")
    if grp.get("fuzzy logic") != grp.get("fuzzy c"):
        sys.exit("generator: fuzzy logic and fuzzy c are not in one cell")
    for o in OTHER:
        n = f" {gnorm(o)} "
        if any(f" {k} " in n for k in c1["n"] if k):
            sys.exit(f"generator: noise skill {o} holds a keyword")
    os.makedirs(os.path.join(a.out, "postings"), exist_ok=True)
    os.makedirs(os.path.join(a.out, "skills"), exist_ok=True)
    pd.DataFrame([(v[0][0], v[1], 1) for v in SOFT.values()], columns=["keyword", "group", "software"]).to_csv(
        os.path.join(a.out, "extra_keywords.tsv"), sep="\t", index=False)
    link = os.path.join(a.out, "baruffaldi2020.pdf")
    if not os.path.exists(link):
        os.symlink(os.path.abspath(a.pdf), link)
    ai_names, ai_w = list(AI), np.array([v[2] for v in AI.values()])
    soft_names, soft_w = list(SOFT), np.array([v[2] for v in SOFT.values()])
    planted = []  # (job_id, year, type, set of canonical AI skills incl. software)
    jid = 380000000
    for y in YEARS:
        prow, srow = [], []
        n = int(3000 * GROWTH[y])
        for _ in range(n):
            jid += int(rng.integers(1, 9))
            t = rng.choice(["ai_many", "ai_soft", "two_soft", "same_group", "one_ai", "none"], p=[0.10, 0.05, 0.03, 0.01, 0.06, 0.75])
            skills, canon = [], set()
            if t == "ai_many":
                k = int(rng.integers(2, 5))
                pick = rng.choice(len(ai_names), size=k, replace=False, p=ai_w / ai_w.sum())
                for i in pick:
                    canon.add(ai_names[i])
                if rng.random() < 0.7:
                    s = soft_names[rng.choice(len(soft_names), p=soft_w / soft_w.sum())]
                    canon.add(s)
            elif t == "ai_soft":
                canon.add(ai_names[rng.choice(len(ai_names), p=ai_w / ai_w.sum())])
                canon.add(soft_names[rng.choice(len(soft_names), p=soft_w / soft_w.sum())])
            elif t == "two_soft":
                for i in rng.choice(len(soft_names), size=2, replace=False):
                    canon.add(soft_names[i])
            elif t == "one_ai":
                canon.add(ai_names[rng.choice(len(ai_names), p=ai_w / ai_w.sum())])
            for c in sorted(canon):  # sorted: set order changes between runs and would change the draws
                if c in AI:
                    names = AI[c][1]
                    raw = names[0] if len(names) == 1 or rng.random() < 0.7 else names[1]
                else:
                    raw = SOFT[c][0][0]
                skills.append(raw)
                if t in ("ai_many", "ai_soft") and rng.random() < 0.08:
                    skills.append(raw)  # the same skill twice in one posting: counted once
            if t == "same_group":
                skills += SAME_GROUP
            skills += list(rng.choice(OTHER, size=int(rng.integers(1, 7)), replace=False))
            rng.shuffle(skills)
            date = f"{y}-{int(rng.integers(1, 13)):02d}-{int(rng.integers(1, 29)):02d}"
            blank_date = rng.random() < 0.003
            prow.append((jid, "" if blank_date else date, rng.choice(["Data Scientist", "Sales Associate", "Software Engineer", ""]),
                         rng.choice(["Acme Corp", "Globex", "", "Initech"])))
            if not blank_date:
                planted.append((jid, y, t, sorted(canon)))
            if rng.random() < 0.002:  # the same posting twice in the posting file: counted once
                prow.append(prow[-1])
            for s in skills:
                srow.append((jid, "" if blank_date else date, s, rng.choice(["", "Data Science", "Information Technology"]),
                             int(s in {v[0][0] for v in SOFT.values()} or s in ("SQL", "Java", "Linux", "Microsoft Excel"))))
            if rng.random() < 0.01:
                srow.append((jid, date, "", "", 0))  # a blank skill row
        pd.DataFrame(prow, columns=["BGTJobId", "JobDate", "CleanTitle", "Employer"]).to_csv(
            os.path.join(a.out, "postings", f"Main_{y}.txt"), sep="\t", index=False)
        pd.DataFrame(srow, columns=["BGTJobId", "JobDate", "Skill", "SkillCluster", "IsSoftware"]).to_csv(
            os.path.join(a.out, "skills", f"Skills_{y}.txt"), sep="\t", index=False)
    ai_types = {"ai_many", "ai_soft"}
    truth = {"raw_to_canonical": {r: c for c, v in AI.items() for r in v[1]} | {v[0][0]: c for c, v in SOFT.items()}}
    for lo, hi in ((2013, 2015), (2012, 2015), (2017, 2019), (2016, 2019)):
        cnt = {}
        n_ai = 0
        for j, y, t, canon in planted:
            if lo <= y <= hi and t in ai_types:
                n_ai += 1
                for c in canon:
                    cnt[c] = cnt.get(c, 0) + 1
        truth[f"{lo}-{hi}"] = {"ai_related_postings": n_ai, "counts": dict(sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])))}
    json.dump(truth, open(os.path.join(a.out, "truth.json"), "w"), indent=1)
    print(f"made-up files in {a.out}: {len(planted)} postings with a date")


if __name__ == "__main__":
    main()
