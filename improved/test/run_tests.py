"""Tests on made-up files only. Never a number of the paper.

    python3 test/run_tests.py <baruffaldi2020.pdf>

Makes made-up files with two seeds, runs the chain, and compares Table 5.1 with the truth the generator planted, under the
default and under the switch early_period = [2012, 2015]. Then plants six errors, each in a copy of the code, and checks that
each one makes the comparison fail. Then checks that a missing input stops the run. Writes ../out/checks.txt.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
lines, failures = [], 0


def note(ok, text):
    global failures
    failures += 0 if ok else 1
    lines.append(f"{'PASSED' if ok else 'FAILED'}  {text}")
    print(lines[-1])


def run(code_dir, inputs, out, settings=None):
    cmd = [PY, os.path.join(code_dir, "run_all.py"), inputs, "--out", out]
    if settings:
        cmd += ["--settings", settings]
    return subprocess.run(cmd, capture_output=True, text=True)


def compare(out, truth, periods):
    """True when every row of Table 5.1 equals the planted truth: names, counts, order, and the number of AI-related postings."""
    t = pd.read_csv(os.path.join(out, "table5_1.tsv"), sep="\t")
    stats = dict(l.strip().split(": ", 1) for l in open(os.path.join(out, "run_stats.txt")) if ": " in l)
    detail, ok = [], True
    for p in periods:
        want = list(truth[p]["counts"].items())[:10]
        got = t[t["period"] == p]
        got_pairs = [(truth["raw_to_canonical"].get(l, "?" + l), int(n)) for l, n in zip(got["label"], got["postings"])]
        same = got_pairs == want and int(stats.get(f"ai_related_postings_{p}", -1)) == truth[p]["ai_related_postings"]
        ok &= same
        detail.append(f"{p}: first {got_pairs[0] if got_pairs else None} against {want[0]}, AI-related postings "
                      f"{stats.get(f'ai_related_postings_{p}')} against {truth[p]['ai_related_postings']}")
    return ok, "; ".join(detail)


def settings_with(work, **kw):
    st = json.load(open(os.path.join(ROOT, "code", "settings.json")))
    st.update(kw)
    p = os.path.join(work, "settings-" + "-".join(kw) + ".json")
    json.dump(st, open(p, "w"))
    return p


def patched_code(work, name, file, old, new):
    d = os.path.join(work, "code-" + name)
    shutil.copytree(os.path.join(ROOT, "code"), d, ignore=shutil.ignore_patterns("__pycache__"))
    f = os.path.join(d, file)
    s = open(f).read()
    if old not in s:
        sys.exit(f"test harness: the text to change for {name} is not in {file}")
    open(f, "w").write(s.replace(old, new))
    return d


def main():
    pdf = os.path.abspath(sys.argv[1])
    work = tempfile.mkdtemp(prefix="t1880-")
    code = os.path.join(ROOT, "code")
    fakes = {}
    for seed in (1880, 7):
        fk = os.path.join(work, f"fake{seed}")
        subprocess.run([PY, os.path.join(HERE, "make_fake.py"), pdf, fk, "--seed", str(seed)], check=True, capture_output=True)
        fakes[seed] = (fk, json.load(open(os.path.join(fk, "truth.json"))))
    for seed, (fk, truth) in fakes.items():
        r = run(code, fk, os.path.join(work, f"out{seed}"))
        ok, d = compare(os.path.join(work, f"out{seed}"), truth, ["2013-2015", "2017-2019"]) if r.returncode == 0 else (False, r.stderr[-300:])
        note(ok, f"seed {seed}, default settings, top 10 and AI-related postings equal the planted truth ({d})")
        s = settings_with(work, early_period=[2012, 2015])
        r = run(code, fk, os.path.join(work, f"out{seed}-a"), s)
        ok, d = compare(os.path.join(work, f"out{seed}-a"), truth, ["2012-2015", "2017-2019"]) if r.returncode == 0 else (False, r.stderr[-300:])
        note(ok, f"seed {seed}, switch early_period = [2012, 2015], equal to the planted truth ({d})")
    fk, truth = fakes[1880]
    planted = {
        "P1 skills counted over all postings, not only AI-related ones":
            (patched_code(work, "p1", "table51.py", 'rows = ai_rows[ai_rows["job_id"].isin(ai_ids)].copy()', "rows = ai_rows.copy()"), None),
        "P2 skill rows counted instead of postings":
            (patched_code(work, "p2", "flag.py", '.drop_duplicates(["job_id", "clean"])', ""), None),
        "P3 2016 counted in the late period":
            (patched_code(work, "p3", "table51.py", 'r = rows[(rows["year"] >= lo)', 'r = rows[(rows["year"] >= (lo - 1 if name == "late" else lo))'), None),
        "P4 rule weakened to one keyword":
            (patched_code(work, "p4", "flag.py", "flags[jid] = is_ai(list(g), soft, st)", "flags[jid] = True"), None),
        "P5 software cap removed":
            (code, settings_with(work, software_cap=None)),
    }
    p2 = list(planted)[1]
    d2 = planted[p2][0]
    f = os.path.join(d2, "table51.py")
    s = open(f).read().replace('rows = rows.drop_duplicates(["job_id", "unit"])', "pass").replace('["job_id"].nunique()', '["job_id"].size()')
    open(f, "w").write(s)
    for name, (cdir, s) in planted.items():
        out = os.path.join(work, "out-" + name[:2])
        r = run(cdir, fk, out, s)
        if r.returncode != 0:
            note(True, f"{name}: the run stopped ({r.stderr.strip()[-120:]})")
            continue
        ok, d = compare(out, truth, ["2013-2015", "2017-2019"])
        note(not ok, f"{name}: caught, the table no longer equals the truth ({d})")
    s = settings_with(work, count_unit="skill")
    r = run(code, fk, os.path.join(work, "out-skill"), s)
    ok, d = compare(os.path.join(work, "out-skill"), truth, ["2013-2015", "2017-2019"]) if r.returncode == 0 else (True, "stopped")
    note(not ok, f"P6 rows by the vendor's skill name instead of by keyword: caught, the table no longer equals the truth ({d})")
    s = settings_with(work, count_unit="group")
    r = run(code, fk, os.path.join(work, "out-group"), s)
    g = pd.read_csv(os.path.join(work, "out-group", "table5_1.tsv"), sep="\t") if r.returncode == 0 else None
    k = pd.read_csv(os.path.join(work, "out1880", "table5_1.tsv"), sep="\t")
    same = g is not None and list(g["label"]) == list(k["label"]) and list(g["postings"]) == list(k["postings"])
    note(same, "switch count_unit = group gives the same table as the default (keyword) here: each planted keyword is alone in its group")
    miss = os.path.join(work, "missing")
    shutil.copytree(fk, miss, symlinks=True)
    shutil.rmtree(os.path.join(miss, "postings"))
    r = run(code, miss, os.path.join(work, "out-miss"))
    stop = [l.split(" in ")[0] for l in (r.stderr + r.stdout).splitlines() if "STOP" in l]
    note(r.returncode != 0 and bool(stop), f"a missing postings folder stops the run ({stop[-1] if stop else 'no STOP message'})")
    os.remove(os.path.join(miss, "baruffaldi2020.pdf"))
    r = run(code, miss, os.path.join(work, "out-miss2"))
    note(r.returncode != 0 and "STOP" in (r.stderr + r.stdout), f"a missing keyword PDF stops the run ({(r.stderr + r.stdout).strip()[-90:]})")
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    with open(os.path.join(ROOT, "out", "checks.txt"), "w") as fh:
        fh.write("Checks on made-up files only (never the authors' data; no number of the paper is reproduced or compared).\n")
        fh.write("\n".join(lines) + f"\n{len(lines) - failures} of {len(lines)} passed\n")
    shutil.rmtree(work)
    print(f"{len(lines) - failures} of {len(lines)} passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
