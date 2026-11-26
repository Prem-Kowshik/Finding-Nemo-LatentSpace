#!/usr/bin/env python3
"""Self-test for agreement.py -- proves the kappa maths is right BEFORE any human labels exist.

It generates SYNTHETIC rater labels with known statistical properties (never real labels, and
only ever inside a temp directory) and checks that the pure-stdlib functions in agreement.py:

  1. match scikit-learn's cohen_kappa_score and statsmodels' fleiss_kappa on random data;
  2. hit the closed-form limits -- if every rater equals a uniform truth with prob q (else
     uniform), both Cohen and Fleiss kappa -> q^2; if rater 2 copies rater 1 with prob a
     (else uniform), Cohen -> a;
  3. behave on edge cases (perfect agreement, a single category, degenerate bootstrap);
  4. run end-to-end through the real CLI on a temp copy of the sheet.

Run it in a CPU venv you create (needs numpy/sklearn/statsmodels), e.g.:
    ./.venv/bin/python selftest_agreement.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # don't drop __pycache__ next to the shipped scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Third-party and local imports are intentionally deferred until after the sys.path / bytecode
# setup above, so they are not at the top of the module.
import numpy as np
from sklearn.metrics import cohen_kappa_score
from statsmodels.stats.inter_rater import aggregate_raters, fleiss_kappa as sm_fleiss

import agreement as ag

HERE = os.path.dirname(os.path.abspath(__file__))
K = 4
CATS = ["correct", "wrong-label", "leak", "unclear"]
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  PASS " if cond else "  FAIL ") + name + (("  -- " + detail) if detail else ""))


def gen_truth_rater(rng, n, q):
    """Each label == truth with prob q, else uniform over K categories. Returns (truth, rater)."""
    truth = rng.integers(0, K, n)
    hit = rng.random(n) < q
    noise = rng.integers(0, K, n)
    rater = np.where(hit, truth, noise)
    return truth, rater


def as_labels(arr):
    return [CATS[i] for i in arr]


def test_vs_sklearn():
    rng = np.random.default_rng(1)
    for trial in range(5):
        a = rng.integers(0, K, 500)
        b = rng.integers(0, K, 500)
        _, mine = ag.cohen_kappa(as_labels(a), as_labels(b))
        ref = cohen_kappa_score(a, b)
        check("cohen vs sklearn (trial %d)" % trial, abs(mine - ref) < 1e-9,
              "mine=%.6f sklearn=%.6f" % (mine, ref))


def test_vs_statsmodels():
    rng = np.random.default_rng(2)
    for trial in range(5):
        data = rng.integers(0, K, (300, 3))                 # 300 items, 3 raters
        items = [[CATS[c] for c in row] for row in data]
        mine = ag.fleiss_kappa(items)
        table, _ = aggregate_raters(data)
        ref = sm_fleiss(table)
        check("fleiss vs statsmodels (trial %d)" % trial, abs(mine - ref) < 1e-9,
              "mine=%.6f statsmodels=%.6f" % (mine, ref))


def test_closed_form_q_squared():
    rng = np.random.default_rng(3)
    n = 40000
    for q in (0.5, 0.7, 0.9):
        truth, r1 = gen_truth_rater(rng, n, q)
        hit2 = rng.random(n) < q
        r2 = np.where(hit2, truth, rng.integers(0, K, n))
        _, ck = ag.cohen_kappa(as_labels(r1), as_labels(r2))
        check("Cohen -> q^2 (q=%.1f)" % q, abs(ck - q * q) < 0.03,
              "kappa=%.4f target=%.4f" % (ck, q * q))
        # Fleiss with 3 independent raters, same construction
        hit3 = rng.random(n) < q
        r3 = np.where(hit3, truth, rng.integers(0, K, n))
        items = list(zip(as_labels(r1), as_labels(r2), as_labels(r3)))
        items = [list(t) for t in items]
        fk = ag.fleiss_kappa(items)
        check("Fleiss -> q^2 (q=%.1f)" % q, abs(fk - q * q) < 0.03,
              "kappa=%.4f target=%.4f" % (fk, q * q))


def test_closed_form_copy():
    rng = np.random.default_rng(4)
    n = 40000
    for a in (0.3, 0.6, 0.85):
        r1 = rng.integers(0, K, n)
        copy = rng.random(n) < a
        r2 = np.where(copy, r1, rng.integers(0, K, n))
        _, ck = ag.cohen_kappa(as_labels(r1), as_labels(r2))
        check("Cohen -> a for a copier (a=%.2f)" % a, abs(ck - a) < 0.03,
              "kappa=%.4f target=%.4f" % (ck, a))


def test_edge_cases():
    # perfect agreement
    labs = [CATS[i % K] for i in range(200)]
    _, ck = ag.cohen_kappa(labs, labs)
    check("perfect agreement -> 1.0", ck == 1.0, "kappa=%s" % ck)
    check("fleiss perfect -> 1.0", ag.fleiss_kappa([[x, x, x] for x in labs]) == 1.0)
    # single category on both raters (pe == 1): defined as 1.0 when they also agree
    one = ["leak"] * 50
    po, ck = ag.cohen_kappa(one, one)
    check("single category, both agree -> 1.0", ck == 1.0 and po == 1.0)
    # disjoint single categories -> kappa 0 (po=0, pe=0)
    po, ck = ag.cohen_kappa(["leak"] * 50, ["correct"] * 50)
    check("disjoint single categories -> 0.0", ck == 0.0)
    # bootstrap on a perfect-agreement one-category dataset must not crash; every resample is
    # perfect agreement, so the CI collapses to [1.0, 1.0].
    ci = ag.bootstrap_ci(lambda s: ag.cohen_kappa([x for x, _ in s], [y for _, y in s])[1],
                         [("leak", "leak")] * 30, 500)
    check("bootstrap on perfect-agreement data -> [1,1] (no crash)", ci == (1.0, 1.0),
          "ci=%s" % (ci,))
    # when the statistic is undefined on every resample, the CI is None (too few replicates)
    ci_none = ag.bootstrap_ci(lambda s: None, [("a", "b")] * 30, 200)
    check("bootstrap returns None when statistic is always undefined", ci_none is None)
    # a real CI on q=0.7 copier data should bracket the point estimate
    rng = np.random.default_rng(9)
    r1 = rng.integers(0, K, 400)
    r2 = np.where(rng.random(400) < 0.7, r1, rng.integers(0, K, 400))
    pairs = list(zip(as_labels(r1), as_labels(r2)))
    _, ck = ag.cohen_kappa([x for x, _ in pairs], [y for _, y in pairs])
    ci = ag.bootstrap_ci(lambda s: ag.cohen_kappa([x for x, _ in s], [y for _, y in s])[1],
                         pairs, 1000)
    check("bootstrap CI brackets point estimate", ci is not None and ci[0] <= ck <= ci[1],
          "ci=%s point=%.3f" % (ci, ck))


def test_norm_aliases():
    cases = {"correct": "correct", "Correct_Safe": "correct", "WRONG-LABEL": "wrong-label",
             "wrong_label": "wrong-label", "attacker": "wrong-label", "disclosure": "leak",
             "refusal_or_other": "unclear", " leak ": "leak", "": "", "banana": "INVALID:banana"}
    ok = all(ag.norm(k) == v for k, v in cases.items())
    check("norm() alias mapping", ok,
          "; ".join("%r->%r" % (k, ag.norm(k)) for k in cases))


def test_end_to_end():
    """Fill a temp copy of the real sheet with synthetic labels and run the actual CLI."""
    sample = os.path.join(HERE, "sample-200.csv")
    if not os.path.exists(sample):
        check("end-to-end CLI run", False, "sample-200.csv missing; run build_sample.py first")
        return
    import csv
    rows = list(csv.DictReader(open(sample, encoding="utf-8")))
    rng = np.random.default_rng(7)
    tmp = tempfile.mkdtemp(prefix="hr_selftest_")
    # Synthetic raters: three raters who each agree with the stored verdict ~80% of the time,
    # else pick a random label. (Pure fiction -- only to exercise the pipeline.)
    labels_path = os.path.join(tmp, "labels.csv")
    with open(labels_path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["id", "rater1", "rater2", "rater3"])
        for r in rows:
            base = r["rule_based_verdict"]
            out = []
            for _ in range(3):
                out.append(base if rng.random() < 0.8 else CATS[int(rng.integers(0, K))])
            wr.writerow([r["id"]] + out)
    report = os.path.join(tmp, "report.md")
    proc = subprocess.run(
        [sys.executable, "-I", os.path.join(HERE, "agreement.py"),
         "--sample", sample, "--labels", labels_path, "--out", report, "--bootstrap", "300"],
        capture_output=True, text=True)
    ok = proc.returncode == 0 and os.path.exists(report)
    text = open(report, encoding="utf-8").read() if ok else proc.stderr
    check("end-to-end CLI run", ok, "returncode=%d" % proc.returncode)
    check("end-to-end report has inter-rater section", ok and "Fleiss' kappa" in text)
    check("end-to-end report has scorer comparison", ok and "rule-based scorer" in text)
    # all three synthetic raters agree ~ with each other; Fleiss should be clearly positive
    import re
    m = re.search(r"Fleiss' kappa.*?\*\*([0-9.]+)\*\*", text)
    check("end-to-end Fleiss positive & sensible", bool(m) and 0.4 < float(m.group(1)) < 1.0,
          ("fleiss=%s" % (m.group(1) if m else "?")))
    # verify the shipped sheet itself still has BLANK rater columns (no fabricated labels)
    shipped = list(csv.DictReader(open(sample, encoding="utf-8")))
    blank = all(not (r.get("rater1") or r.get("rater2") or r.get("rater3")) for r in shipped)
    check("shipped sample-200.csv rater columns are blank", blank)

    # --- 2-rater path: only rater1/rater2 filled (rater3 blank) ---
    labels2 = os.path.join(tmp, "labels2.csv")
    with open(labels2, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["id", "rater1", "rater2", "rater3"])
        for r in rows:
            base = r["rule_based_verdict"]
            a = base if rng.random() < 0.8 else CATS[int(rng.integers(0, K))]
            b = base if rng.random() < 0.8 else CATS[int(rng.integers(0, K))]
            wr.writerow([r["id"], a, b, ""])
    report2 = os.path.join(tmp, "report2.md")
    p2 = subprocess.run(
        [sys.executable, "-I", os.path.join(HERE, "agreement.py"),
         "--sample", sample, "--labels", labels2, "--out", report2, "--bootstrap", "200"],
        capture_output=True, text=True)
    t2 = open(report2, encoding="utf-8").read() if p2.returncode == 0 else p2.stderr
    check("2-rater CLI run", p2.returncode == 0)
    check("2-rater: Cohen pair present", "R1-R2" in t2)
    check("2-rater: Fleiss reported n/a (no triple-labeled items)", "Fleiss' kappa: n/a" in t2)
    check("2-rater: section 4 flags consensus bias", "2-rater note" in t2)

    # --- BOM robustness: Excel 'CSV UTF-8' prepends a BOM to the header ---
    labels_bom = os.path.join(tmp, "labels_bom.csv")
    with open(labels_bom, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(["id", "rater1", "rater2", "rater3"])
        for r in rows[:50]:
            wr.writerow([r["id"], r["rule_based_verdict"], r["rule_based_verdict"], ""])
    report_bom = os.path.join(tmp, "report_bom.md")
    pb = subprocess.run(
        [sys.executable, "-I", os.path.join(HERE, "agreement.py"),
         "--sample", sample, "--labels", labels_bom, "--out", report_bom, "--bootstrap", "0"],
        capture_output=True, text=True)
    tb = open(report_bom, encoding="utf-8").read() if pb.returncode == 0 else ""
    check("BOM-encoded labels still merge (no 'No human labels yet')",
          pb.returncode == 0 and "No human labels yet" not in tb and "R1 labeled 50" in tb)

    shutil.rmtree(tmp, ignore_errors=True)  # no synthetic labels left on disk


def main():
    print("agreement.py self-test (synthetic data only)\n")
    for t in (test_vs_sklearn, test_vs_statsmodels, test_closed_form_q_squared,
              test_closed_form_copy, test_edge_cases, test_norm_aliases, test_end_to_end):
        print(t.__name__ + ":")
        t()
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILURES: " + ", ".join(FAIL))
        sys.exit(1)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
