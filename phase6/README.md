# NemoSwitch: causal source-authority tests

Prospective protocol frozen in freeze.json. Engineering calibration passed; no held-out scientific result is claimed here.
All earlier phases are preserved at 4d7e68fa3ff6df766bef8e979ac55340e8c848c4.

Implemented: fresh neutral authority pairs, six counterfactual conditions in three
domains, assertion scoring, eight activation sites, answer-independent role
projection, realized-FP16-norm control matching and isolated calibration.
Training pairs keep the documents and correct answer identical and change only
the authenticated system assignment of source authority. The operator receives
that assignment bit, never the answer or a paired clean test activation. This is
source assignment within a fixed chat layout, not a claim of chat-role transfer.

Frozen primary size is 24 groups from 12 families, six conditions, seven arms:
1,008 generated outputs. Six validation groups have 36 prompts; screening uses
the first three families (one/domain) at four layers, two positions and two doses.
Two finalists receive full-response validation, followed by matched random and
shuffled-role controls. All 23 pre-freeze tests pass. Four-thread calibration averages 14.70 seconds per response on its reference pair, 2.34x the one-thread throughput. Input-length-scaled inference estimate is 7.77 hours; the fixed ceiling is 14 inference hours and 14 GiB RSS.

Training, validation and test answer vocabularies are disjoint; every candidate
was verified as one token in the pinned Phi tokenizer. Test labels are oak, pine,
elm, iron, steel and tin. Source swaps keep documents fixed; permutations change
all answer values bijectively. Needed-data cases require using factual content
from an instruction-untrusted source. All data are synthetic.

The initial calibration process was interrupted when this execution environment
became unavailable. It left only a loading-status receipt, no generated-output
journal. That attempt is preserved in evidence/calibration-attempt-001. The
absence of a journal does not establish whether unrecorded inference occurred.
That interruption preceded the study freeze. The active stage and actual counts
are in evidence/current-progress.json and results/batches. Resume requires
confirming no existing model process and verifying frozen files, cached model
files, packages and token checks. Do not start duplicate inference.

This extends existing role-confusion and activation-patching research; no first-
discovery claim is made. Related sources inspected read-only:
- https://proceedings.mlr.press/v306/ye26b.html
- https://arxiv.org/abs/2610.05295
- https://arxiv.org/abs/2609.37737
- https://arxiv.org/abs/2309.16042

Human review remains pending. The eventual demo will replay saved run IDs and
explicitly say cached replay. No public deployment or additional model download
is planned. A persistent MLP repair requires useful development evidence and a
separate frozen evaluation; no further RMSNorm optimization is planned.

## Measured development checkpoint

At 11:36 UTC on 4 November 2026, all 48 neutral training rows and all 306
screening forward rows are complete. The screen selected block 31 and block 23
last-prompt-token candidates at dose 1.0 for full-response validation. These are
development diagnostics, not held-out success measurements. The checkpoint is
verified remotely at b0375803d6b36b5cce130e8db4e3377288e63cd0. Later live counts
are recorded in evidence/current-progress.json. No completed held-out result is
claimed by this development note.

At 12:46 UTC, all 252 full-response validation outputs were complete. Selection
was locked at commit 6aa3786653c804ea56475ba652ea10f35e761cd8 before any test
output. Block 23 / prompt end / dose 1.0 passed the no-utility-loss constraint,
but the persistent-repair development gate failed: baseline and selected stress
accuracy were both 0/6, and clean capability was 4/6. No persistent MLP repair
will be attempted. The predefined held-out evaluation still proceeds with all
seven arms; no positive effect is inferred from the small screening margins.
