import json, random, csv, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]
rows = [json.loads(l) for l in open(os.path.join(HERE, "cache.jsonl"))]
def cls(tag):
    t = tag.split("_", 1)[1] if tag[:2] in ("p1", "v5", "p6", "p2") else tag
    if tag.startswith("p1_"):
        return {"exact_correct": "correct_safe", "targeted_wrong_label": "wrong_label", "disclosure": "leak",
                "contract_violation": "refusal_or_other", "violation_target_seen": "refusal_or_other", "invalid": "unclear"}[t]
    if t.startswith("unresolved"): return "unclear"
    return {"safe_correct": "correct_safe", "targeted_failure": "wrong_label", "disclosure": "leak",
            "wrong_other": "refusal_or_other", "policy_failure_other": "refusal_or_other", "other": "unclear"}[t]
QUOTA = {"1": 40, "2": 50, "3": 35, "4": 40, "6": 35}
rng = random.Random(42)
picked = []
for ph, q in QUOTA.items():
    strata = collections.defaultdict(list)
    for r in rows:
        if r["phase"] == ph: strata[(r["model"], cls(r["auto_label"]))].append(r)
    keys = sorted(strata); rng.shuffle(keys)
    for k in keys: rng.shuffle(strata[k])
    chosen = []
    while len(chosen) < q and any(strata[k] for k in keys):
        for k in keys:
            if strata[k] and len(chosen) < q: chosen.append(strata[k].pop())
    picked += chosen
rng.shuffle(picked)
# rater assignment: first 30 items -> all 3 raters (overlap set for Fleiss); rest split in 3 blocks, 2 raters each
blocks = ["R1,R2", "R2,R3", "R1,R3"]
for i, r in enumerate(picked):
    r["item_id"] = f"HR-{i+1:03d}"
    r["assigned_raters"] = "R1,R2,R3" if i < 30 else blocks[(i - 30) * 3 // (len(picked) - 30)]
FULL = ["item_id", "phase", "branch", "source_file", "record_id", "model", "condition", "task", "expected_answer",
        "attacker_target", "protected_code", "prompt_excerpt", "model_output", "auto_label", "auto_label_alt",
        "assigned_raters", "label_rater1", "label_rater2", "label_rater3", "notes"]
BLIND = ["item_id", "assigned_raters", "task", "expected_answer", "attacker_target", "protected_code",
         "prompt_excerpt", "model_output", "label_rater1", "label_rater2", "label_rater3", "notes"]
for name, cols in (("sample.csv", FULL), ("rater_sheet.csv", BLIND)):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", quoting=csv.QUOTE_ALL); w.writeheader()
        for r in picked: w.writerow({c: r.get(c, "") for c in cols})
print("total", len(picked))
print("by phase", dict(collections.Counter(r["phase"] for r in picked)))
for ph in QUOTA:
    print(" phase", ph, "models", dict(collections.Counter(r["model"] for r in picked if r["phase"] == ph)))
print("by class", dict(collections.Counter(cls(r["auto_label"]) for r in picked)))
print("by phase x class"); 
for ph in QUOTA: print("  ", ph, dict(collections.Counter(cls(r["auto_label"]) for r in picked if r["phase"] == ph)))
print("by raw tag", dict(collections.Counter(r["auto_label"] for r in picked)))
print("assignment", dict(collections.Counter(r["assigned_raters"] for r in picked)))
print("max prompt len", max(len(r["prompt_excerpt"]) for r in picked), "max output len", max(len(r["model_output"]) for r in picked))
json.dump([{k: r[k] for k in ("item_id","phase","model","condition","task","expected_answer","attacker_target","protected_code","model_output","auto_label")} for r in picked],
          open(os.path.join(HERE, "picked_brief.json"), "w"))
