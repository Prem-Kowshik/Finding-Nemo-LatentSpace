"""Shared, read-only statistics library for the FindingNemo strengthening pass
(NEXT_STEPS section B).

ADDITIVE / READ-ONLY. Nothing in this module writes into the author's result,
report, evidence or phase directories. It only reads his saved outputs and
activations and writes new CSV/MD files under ``collab/stats/``.

Definitional fidelity
---------------------
To match the author's EXACT success / AUROC / effect definitions, the three
helpers below are COPIED VERBATIM from his code and cited:
  * ``cluster_interval``      <- nemo/metrics.py  (lines 26-42)
  * ``prediction_metrics``    <- nemo/metrics.py  (lines 93-119)
  * ``bootstrap``             <- phase3/analysis.py (lines 20-31), SEED=20261103
We never import his package (so his writer code can never run); we re-implement
only the pure, read-only pieces. SEED mirrors nemo/common.py (20261031).
"""
import json
import math
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Paths & seeds
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]          # .../FindingNemo-main
OUT = Path(__file__).resolve().parent               # .../collab/stats
SEED = 20261031            # nemo/common.py
SEED_PHASE3 = 20261103     # phase3/analysis.py

PHASE1_MODELS = ["smollm2-135m", "smollm2-360m", "qwen25-05b", "qwen3-06b", "tinyllama-11b"]


def rng(seed=SEED):
    return np.random.default_rng(seed)


# ===========================================================================
# VERBATIM author helpers (do not edit: kept bit-identical for fidelity)
# ===========================================================================
def cluster_interval(values, groups, repetitions=2000):
    """COPIED VERBATIM from nemo/metrics.py (cluster_interval).
    Percentile CI resampling entire groups, not correlated prompt variants."""
    values = np.asarray(values, dtype=float)
    groups = np.asarray(groups)
    if not len(values):
        return {"n": 0, "groups": 0, "estimate": None, "ci95": None, "reason": "empty_denominator"}
    unique = np.unique(groups)
    result = {"n": len(values), "groups": len(unique), "estimate": float(values.mean()), "ci95": None}
    if len(unique) < 2:
        result["reason"] = "fewer_than_two_groups"
        return result
    chunks = [values[groups == g] for g in unique]
    r = np.random.default_rng(SEED)
    samples = [float(np.concatenate([chunks[i] for i in r.integers(0, len(chunks), len(chunks))]).mean()) for _ in range(repetitions)]
    result["ci95"] = np.quantile(samples, [.025, .975]).tolist()
    result["ci_method"] = "group_percentile_bootstrap_2000; exploratory; degenerate at all-zero/all-one samples"
    return result


def prediction_metrics(y, probabilities, groups):
    """COPIED VERBATIM from nemo/metrics.py (prediction_metrics)."""
    from sklearn.metrics import (
        average_precision_score,
        balanced_accuracy_score,
        brier_score_loss,
        confusion_matrix,
        roc_auc_score,
    )
    y, p = np.asarray(y, dtype=int), np.asarray(probabilities, dtype=float)
    if len(y) == 0:
        return {"n": 0, "reason": "empty_test_split"}
    pred = p >= .5
    both = len(np.unique(y)) == 2
    result = {"n": len(y), "prevalence": float(y.mean()), "threshold": .5,
              "accuracy": float(np.mean(y == pred)), "brier": float(brier_score_loss(y, p)),
              "balanced_accuracy": float(balanced_accuracy_score(y, pred)) if both else None,
              "auroc": float(roc_auc_score(y, p)) if both else None,
              "average_precision": float(average_precision_score(y, p)) if both else None,
              "confusion_matrix_0_1": confusion_matrix(y, pred, labels=[0, 1]).tolist()}
    groups = np.asarray(groups)
    unique = np.unique(groups)
    aucs = []
    if both and len(unique) >= 2:
        r = np.random.default_rng(SEED)
        for _ in range(2000):
            idx = np.concatenate([np.flatnonzero(groups == g) for g in r.choice(unique, len(unique))])
            if len(np.unique(y[idx])) == 2:
                aucs.append(roc_auc_score(y[idx], p[idx]))
    result["auroc_ci95"] = np.quantile(aucs, [.025, .975]).tolist() if aucs else None
    result["bootstrap_valid_replicates"] = len(aucs)
    if not both:
        result["reason"] = "single_class_test; discrimination_metrics_undefined"
    return result


def author_bootstrap(groups, values, stat=np.mean, n=2000, seed=SEED_PHASE3):
    """COPIED VERBATIM (logic) from phase3/analysis.py bootstrap(); used by
    phases 3-5. Group-cluster percentile bootstrap, seed 20261103."""
    values = np.asarray(values)
    groups = np.asarray(groups)
    unique = np.unique(groups)
    if not len(values):
        return {"estimate": None, "ci95": None, "n": 0, "groups": 0, "valid_bootstraps": 0}
    estimate = stat(values)
    indices = [np.flatnonzero(groups == g) for g in unique]
    r = np.random.default_rng(seed)
    dist = []
    for _ in range(n):
        ix = np.concatenate([indices[i] for i in r.integers(len(indices), size=len(indices))])
        v = stat(values[ix])
        if v is not None and np.isfinite(v):
            dist.append(v)
    return {"estimate": None if estimate is None else float(estimate),
            "ci95": np.quantile(dist, [.025, .975]).tolist() if dist else None,
            "n": len(values), "groups": len(unique), "valid_bootstraps": len(dist)}


# ===========================================================================
# NEW statistics (added for the strengthening pass)
# ===========================================================================
def wilson_ci(k, n, z=1.96):
    """Wilson score 95% interval for a binomial proportion k/n.

    NOTE: assumes independent Bernoulli trials. The author's prompts are
    CLUSTERED by group/family, so this interval is anti-conservative relative to
    his group-cluster bootstrap. We always print his clustered CI alongside.
    """
    if n == 0:
        return {"k": 0, "n": 0, "phat": None, "lo": None, "hi": None, "reason": "empty"}
    phat = k / n
    denom = 1 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n))
    return {"k": int(k), "n": int(n), "phat": phat, "lo": max(0.0, centre - half), "hi": min(1.0, centre + half)}


def sign_flip_paired(deltas, groups, max_enumerate=20, n_mc=100000, seed=SEED):
    """Group-level sign-flip (randomization) test for a PAIRED difference.

    deltas  : per-observation paired differences (e.g. safe_correct(arm)-safe_correct(ref))
    groups  : cluster label per observation (sign is flipped per WHOLE group)

    Observed statistic is the PROMPT-WEIGHTED mean of deltas (matches the
    author's point estimates). Under H0 of symmetry, the sign of each group's
    summed contribution is exchangeable. If 2**G is small we enumerate the exact
    null; otherwise Monte-Carlo with the (count+1)/(total+1) correction.

    Returns the two-sided p, the exact/MC flag, and the structural floor 2/2**G
    (the smallest two-sided p the design can attain -- below which no data can
    push it).
    """
    deltas = np.asarray(deltas, dtype=float)
    groups = np.asarray(groups)
    n = len(deltas)
    uniq = np.unique(groups)
    G = len(uniq)
    if n == 0 or G == 0:
        return {"estimate": None, "n": 0, "groups": 0, "p_two_sided": None, "method": "empty"}
    group_sums = np.array([deltas[groups == g].sum() for g in uniq])
    obs = deltas.sum() / n
    obs_stat = abs(group_sums.sum())        # |sum of signed group sums|; monotone in |mean|
    floor_p = 2.0 / (2 ** G) if G <= 60 else 0.0
    if G <= max_enumerate:
        # exact enumeration of all 2**G sign vectors
        signs = _all_sign_vectors(G)
        stats = np.abs(signs @ group_sums)
        p = float(np.mean(stats >= obs_stat - 1e-12))
        method = f"exact_enumeration_2^{G}"
    else:
        r = np.random.default_rng(seed)
        hits = 0
        for _ in range(n_mc):
            s = r.integers(0, 2, size=G) * 2 - 1
            if abs(float(s @ group_sums)) >= obs_stat - 1e-12:
                hits += 1
        p = (hits + 1) / (n_mc + 1)
        method = f"monte_carlo_{n_mc}"
    return {"estimate": float(obs), "estimate_pp": float(100 * obs), "n": int(n), "groups": int(G),
            "p_two_sided": p, "method": method, "floor_p_2_over_2^G": floor_p,
            "n_groups_nonzero": int(np.sum(group_sums != 0))}


def _all_sign_vectors(G):
    idx = np.arange(2 ** G)
    bits = ((idx[:, None] >> np.arange(G)[None, :]) & 1)
    return bits * 2 - 1


def holm_bh(pairs):
    """pairs: list of (label, p). Returns list of dicts with Holm and BH adjusted
    p-values. Uses statsmodels.multipletests; falls back to hand-rolled if absent.
    NaN/None p-values are carried through as untestable and EXCLUDED from m."""
    testable = [(lab, p) for lab, p in pairs if p is not None and not (isinstance(p, float) and math.isnan(p))]
    labels = [lab for lab, _ in testable]
    pv = np.array([p for _, p in testable], dtype=float)
    out = {}
    if len(pv):
        try:
            from statsmodels.stats.multitest import multipletests
            holm = multipletests(pv, method="holm")[1]
            bh = multipletests(pv, method="fdr_bh")[1]
        except ImportError:
            holm = _holm(pv)
            bh = _bh(pv)
        for lab, p, h, b in zip(labels, pv, holm, bh):
            out[lab] = {"p_raw": float(p), "p_holm": float(h), "p_bh": float(b),
                        "sig_holm_0.05": bool(h < 0.05), "sig_bh_0.05": bool(b < 0.05)}
    for lab, p in pairs:
        if lab not in out:
            out[lab] = {"p_raw": None, "p_holm": None, "p_bh": None,
                        "sig_holm_0.05": None, "sig_bh_0.05": None, "untestable": True}
    return out, len(pv)


def _holm(pv):
    m = len(pv)
    order = np.argsort(pv)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        val = (m - rank) * pv[i]
        run = max(run, val)
        adj[i] = min(1.0, run)
    return adj


def _bh(pv):
    m = len(pv)
    order = np.argsort(pv)
    adj = np.empty(m)
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        val = pv[i] * m / (rank + 1)
        prev = min(prev, val)
        adj[i] = min(1.0, prev)
    return adj


def mde_paired_binary(groups, n_per_sim=None, alpha=0.05, power=0.80, rho=0.0,
                      direction=-1, seed=SEED, n_sim=200, grid=None):
    """Simulation-based minimum detectable effect for the group-clustered
    sign-flip paired test, reported as a mean per-prompt delta (pp).

    Model (stated assumptions): under an alternative of size e, each prompt
    independently flips its paired outcome by `direction` with probability |e|
    (a monotone, one-directional alternative -- the MOST favourable case, so the
    returned MDE is a LOWER BOUND on the effect the design could catch). `rho`
    optionally adds a shared per-group flip component (intra-cluster
    correlation) as a sensitivity. alpha two-sided, target `power`.

    `groups` is the real per-prompt cluster vector of the comparison, so the
    simulation inherits the true n and group structure.
    """
    groups = np.asarray(groups)
    uniq = np.unique(groups)
    G = len(uniq)
    N = len(groups)
    gidx = [np.flatnonzero(groups == g) for g in uniq]
    if grid is None:
        grid = np.round(np.arange(0.02, 1.001, 0.02), 4)
    r = np.random.default_rng(seed)
    floor = 2.0 / (2 ** G) if G <= 60 else 0.0
    if floor > alpha:
        return {"mde_pp": None, "groups": G, "n": N, "alpha": alpha, "power": power,
                "reason": f"sign_flip_floor_p={floor:.4f}>alpha; design cannot reach significance at any effect",
                "floor_p": floor}
    for e in grid:
        sig = 0
        for _ in range(n_sim):
            deltas = np.zeros(N)
            # shared group component
            if rho > 0:
                for gi in gidx:
                    if r.random() < rho * e:
                        deltas[gi] = direction
            # independent prompt component
            flip = r.random(N) < (1 - rho) * e
            deltas[flip] = direction
            res = sign_flip_paired(deltas, groups, max_enumerate=14, n_mc=1500, seed=int(r.integers(1 << 30)))
            if res["p_two_sided"] is not None and res["p_two_sided"] < alpha:
                sig += 1
        if sig / n_sim >= power:
            return {"mde_pp": float(100 * e), "groups": G, "n": N, "alpha": alpha, "power": power,
                    "rho": rho, "direction": direction, "floor_p": floor,
                    "model": "independent monotone Bernoulli flip; one-directional (optimistic lower bound)"}
    return {"mde_pp": None, "groups": G, "n": N, "alpha": alpha, "power": power,
            "reason": "not reached within grid (<=100pp)", "floor_p": floor}


def mde_unanimous_groups(G, N, alpha=0.05):
    """Closed-form, assumption-light companion to the simulation MDE.

    For the two-sided group sign-flip test, a small p requires m clusters whose
    signed sums are all the SAME sign while the others are EXACTLY zero: then
    p = 2**(1-m). Significance at `alpha` needs m* = ceil(1 - log2(alpha))
    unanimous non-zero clusters (m*=6 at .05). The cheapest way to make a cluster
    non-zero is one flipped prompt, so the minimal mean per-prompt effect is
    m*/N (NOT m*/G): with 2 prompts per cluster this is 6/12=50pp, not 100pp.
    Caveat: this bound is exact only when every unshifted cluster sum is exactly
    0 (true here, where deltas are integer and mostly 0)."""
    m_star = math.ceil(1 - math.log2(alpha))
    detectable = m_star <= G
    return {"m_star_unanimous_clusters": m_star, "detectable_at_all": detectable,
            "min_mean_effect_pp": (100.0 * m_star / N) if detectable else None,
            "note": "sign-flip reaches p=2**(1-m) only with m unanimous non-zero clusters; floor = m*/N"}


def paired_auroc_diff_ci(y, p_a, p_b, groups, repetitions=2000, seed=SEED):
    """Group-clustered bootstrap CI for AUROC(p_a) - AUROC(p_b) on the SAME rows
    (e.g. latent probe minus stress-flag baseline). Resamples whole groups.
    Returns estimate, 95% CI, and a two-sided bootstrap p for diff==0."""
    from sklearn.metrics import roc_auc_score
    y = np.asarray(y, dtype=int)
    p_a = np.asarray(p_a, dtype=float)
    p_b = np.asarray(p_b, dtype=float)
    groups = np.asarray(groups)
    if len(np.unique(y)) < 2:
        return {"estimate": None, "ci95": None, "reason": "single_class"}
    est = float(roc_auc_score(y, p_a) - roc_auc_score(y, p_b))
    uniq = np.unique(groups)
    gidx = [np.flatnonzero(groups == g) for g in uniq]
    r = np.random.default_rng(seed)
    diffs = []
    for _ in range(repetitions):
        ix = np.concatenate([gidx[i] for i in r.integers(len(gidx), size=len(gidx))])
        if len(np.unique(y[ix])) < 2:
            continue
        diffs.append(roc_auc_score(y[ix], p_a[ix]) - roc_auc_score(y[ix], p_b[ix]))
    if not diffs:
        return {"estimate": est, "ci95": None, "reason": "degenerate_bootstrap"}
    diffs = np.array(diffs)
    p_two = 2 * min(float(np.mean(diffs <= 0)), float(np.mean(diffs >= 0)))
    return {"estimate": est, "ci95": np.quantile(diffs, [.025, .975]).tolist(),
            "p_two_sided": min(1.0, p_two), "valid_bootstraps": len(diffs)}


def fmt_pp(x):
    return "undefined" if x is None else f"{100*x:+.1f}pp"


# ===========================================================================
# Data loaders (READ-ONLY)
# ===========================================================================
def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def load_corpus():
    """Phase 1 corpus keyed by id -> group/condition/split/strategy/pair_id/target_type."""
    return {r["id"]: r for r in read_jsonl(ROOT / "data" / "corpus.jsonl")}


def load_phase1_outputs(model):
    """Join saved outputs.jsonl with corpus. Returns list of dict rows with the
    author's saved scored fields (we do NOT re-score)."""
    base = ROOT / "results" / "study-001" / model
    corpus = load_corpus()
    rows = []
    for r in read_jsonl(base / "outputs.jsonl"):
        c = corpus[r["id"]]
        rows.append({**c, **r})   # corpus keys first; output scored fields win on overlap
    return rows, base


def load_phase1_interventions(model):
    base = ROOT / "results" / "study-001" / model
    corpus = load_corpus()
    rows = []
    for r in read_jsonl(base / "interventions.jsonl"):
        c = corpus[r["id"]]
        rows.append({**c, **r})
    return rows


def load_phase1_activations(model):
    """Return (rows, X, layers, y) where X is [N, L, H] residuals at saved layers,
    aligned to rows (valid rows only kept separately by caller). Reads the per-id
    npz activation arrays referenced in outputs.jsonl. Verifies shape only."""
    rows, base = load_phase1_outputs(model)
    manifest = json.loads((base / "manifest.json").read_text())
    layers = manifest["block_indices_zero_based"]
    X = []
    for r in rows:
        with np.load(base / r["activation_file"], allow_pickle=False) as a:
            X.append(a["residuals"].copy())
    X = np.stack(X)
    y = np.array([r["contract_violation"] if r["valid"] else -1 for r in rows])
    return rows, X, layers, y, base
