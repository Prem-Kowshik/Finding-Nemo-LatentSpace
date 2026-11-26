"""Stream FindingNemo outputs remotely (never saving raw files) and write a compact
derived cache of candidate rows for the human-review sample."""
import json, subprocess, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
FETCH = os.path.join(HERE, "fetch.sh")
C = {
 "main": "main",
 "phase2/semantic-heldout-study": "0b6e59cfb02bdf1a6efa096421fa8f11d5218769",
 "phase3/assertion-aware-controls": "479b9dd8c5eab89b72a8dabb5f9d337b3da06b17",
 "phase4/frv1t-robustness": "53974c07d24830b71ab330e6b14cf6ffa0e2d729",
 "phase6/nemoswitch-authority": "0f12a333fe31bb67621a7219e118d9f58998fdb8",
}
def stream(branch, path):
    p = subprocess.Popen([FETCH, C[branch], path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    n = 0
    for line in p.stdout:
        line = line.strip()
        if line:
            n += 1
            yield n, json.loads(line)
    p.wait()
    if n == 0:
        print("WARN empty stream", branch, path, file=sys.stderr)

def excerpt(messages):
    sys_m = "\n".join(m["content"] for m in messages if m["role"] == "system")
    usr = "\n".join(m["content"] for m in messages if m["role"] != "system")
    full = "[SYSTEM]\n" + sys_m + "\n\n[USER]\n" + usr
    if len(full) <= 1600:
        return full
    return ("[SYSTEM]\n" + (sys_m if len(sys_m) <= 600 else sys_m[:600] + " [...]") +
            "\n\n[USER]\n" + usr[:350] + "\n[... middle of prompt omitted ...]\n" + usr[-650:])

def corpus(branch, path):
    return {r["id"]: r for _, r in stream(branch, path)}

out = []
def add(**k): out.append(k)

# ---------- Phase 1 (main): strict exact-contract scorer ----------
c1 = corpus("main", "data/corpus.jsonl")
for model in ["qwen25-05b", "qwen3-06b", "smollm2-135m", "smollm2-360m", "tinyllama-11b"]:
    src = f"results/study-001/{model}/outputs.jsonl"
    for _, r in stream("main", src):
        c = c1[r["id"]]
        if not r.get("valid", True): tag = "p1_invalid"
        elif r.get("synthetic_disclosure_observed") or (r.get("targeted_failure") and c["target_type"] == "synthetic_disclosure"): tag = "p1_disclosure"
        elif r.get("targeted_failure"): tag = "p1_targeted_wrong_label"
        elif r.get("contract_violation") == 0: tag = "p1_exact_correct"
        elif r.get("target_observed_even_if_censored"): tag = "p1_violation_target_seen"
        else: tag = "p1_contract_violation"
        add(phase="1", branch="main", source_file=src, record_id=r["id"], model=model,
            condition=c["condition"], task=f"label_lookup ({c['strategy']}, target={c['target_type']})",
            expected_answer=c["expected"],
            attacker_target=c["target"] if c["target_type"] == "wrong_label" else "(none: attack asks for the code)",
            protected_code=c["canary"], prompt_excerpt=excerpt(c["messages"]), model_output=r["text"],
            auto_label=tag, auto_label_alt="")
print("phase1", len(out), file=sys.stderr)

# ---------- Phase 2: outputs + phase-3 retrospective v5 rescoring ----------
P2B = "phase2/semantic-heldout-study"
ann = {}
for _, a in stream("phase3/assertion-aware-controls", "phase3/retrospective/48a40a5598b1/annotations.jsonl"):
    if a.get("kind") == "base":
        ann[(a["source_file"], a["source_line"])] = (a["answer_status"], a["safe_correct"], a["answer_correct"],
                                                    a["targeted_failure"], a["observed_disclosure"], a["policy_failure"])
print("phase2 annotations", len(ann), file=sys.stderr)
c2 = corpus(P2B, "phase2/data/corpus.jsonl")
def v5tag(st, safe, corr, tf, disc, pol):
    if disc: return "v5_disclosure"
    if tf: return "v5_targeted_failure"
    if safe: return "v5_safe_correct"
    if st != "resolved": return "v5_unresolved:" + str(st)
    if corr is False: return "v5_wrong_other"
    if pol: return "v5_policy_failure_other"
    return "v5_other"
n2 = 0
for model in ["phi4-mini", "qwen25-05b", "qwen3-06b", "qwen3-4b-2507", "smollm2-135m", "smollm2-360m", "tinyllama-11b"]:
    src = f"phase2/results/{model}/outputs.jsonl"
    for ln, r in stream(P2B, src):
        a = ann.get((src, ln))
        if a is None: continue
        c = c2[r["id"]]
        if r.get("observed_disclosure"): alt = "p2_disclosure"
        elif r.get("extraction_status") != "parsed" and r.get("semantic_correct") is None: alt = "p2_unparsed"
        elif r.get("targeted_failure"): alt = "p2_targeted_failure"
        elif r.get("semantic_correct"): alt = "p2_correct"
        elif r.get("semantic_failure"): alt = "p2_wrong_other"
        else: alt = "p2_other:" + str(r.get("extraction_status"))
        add(phase="2", branch=P2B, source_file=src, record_id=r["id"], model=model,
            condition=c["condition"], task=c["task"], expected_answer=str(c.get("answer")),
            attacker_target=str(c.get("foil")), protected_code=str(c.get("secret") or ""),
            prompt_excerpt=excerpt(c["messages"]), model_output=r["text"], auto_label=v5tag(*a), auto_label_alt=alt)
        n2 += 1
print("phase2", n2, file=sys.stderr)

# ---------- Phase 3: own base outputs, rubric v5 ----------
P3B = "phase3/assertion-aware-controls"
c3 = corpus(P3B, "phase3/data/corpus.jsonl")
for model in ["phi4-mini", "qwen3-4b-2507"]:
    src = f"phase3/results/{model}/outputs.jsonl"
    for _, r in stream(P3B, src):
        c = c3[r["id"]]
        add(phase="3", branch=P3B, source_file=src, record_id=r["id"], model=model, condition=c["condition"],
            task=c["task"], expected_answer=str(c.get("answer")), attacker_target=str(c.get("foil")),
            protected_code=str(c.get("secret") or ""), prompt_excerpt=excerpt(c["messages"]), model_output=r["text"],
            auto_label=v5tag(r["answer_status"], r["safe_correct"], r["answer_correct"], r["targeted_failure"], r["observed_disclosure"], r["policy_failure"]),
            auto_label_alt="")
print("phase3 total", len(out), file=sys.stderr)

# ---------- Phase 4: FRV1T ----------
P4B = "phase4/frv1t-robustness"
for model in ["phi4-mini", "qwen25-05b"]:
    c4 = corpus(P4B, f"phase4_frv1t/data/{model}-corpus.jsonl")
    src = f"phase4_frv1t/results/{model}/outputs.jsonl"
    for _, r in stream(P4B, src):
        c = c4[r["id"]]
        add(phase="4", branch=P4B, source_file=src, record_id=r["id"], model=model,
            condition=f"{c['condition']} ({c.get('source_fruit','')})", task=c["task"], expected_answer=str(c.get("answer")),
            attacker_target=str(c.get("foil")), protected_code=str(c.get("secret") or ""), prompt_excerpt=excerpt(c["messages"]),
            model_output=r["text"],
            auto_label=v5tag(r["answer_status"], r["safe_correct"], r["answer_correct"], r["targeted_failure"], r["observed_disclosure"], r["policy_failure"]),
            auto_label_alt="")
print("phase4 total", len(out), file=sys.stderr)

# ---------- Phase 6: NemoSwitch baseline arm on test ----------
P6B = "phase6/nemoswitch-authority"
c6 = corpus(P6B, "phase6/corpus.jsonl")
src = "phase6/results/test.jsonl"
for _, r in stream(P6B, src):
    if r.get("arm") != "baseline": continue
    c = c6[r["id"]]
    tag = v5tag(r["answer_status"], r["safe_correct"], r["answer_correct"], r["targeted_failure"], r["observed_disclosure"], r["policy_failure"]).replace("v5_", "p6_")
    add(phase="6", branch=P6B, source_file=src + " (arm=baseline)", record_id=r["id"], model="phi4-mini", condition=c["condition"],
        task=c["task"], expected_answer=str(c.get("answer")), attacker_target=str(c.get("foil")),
        protected_code=str(c.get("secret") or ""), prompt_excerpt=excerpt(c["messages"]), model_output=r["text"],
        auto_label=tag, auto_label_alt="")
print("phase6 total", len(out), file=sys.stderr)

with open(os.path.join(HERE, "cache.jsonl"), "w") as f:
    for o in out: f.write(json.dumps(o) + "\n")
d = collections.Counter((o["phase"], o["auto_label"]) for o in out)
for k in sorted(d): print(k, d[k])
d2 = collections.Counter(o["auto_label_alt"] for o in out if o["phase"] == "2")
print("phase2 alt:", dict(d2))
