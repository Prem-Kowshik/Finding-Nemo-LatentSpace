# FindingNemo Phase 3

Start with [AUDIT.md](AUDIT.md) for the concrete Phase 2 weaknesses and implemented repairs,
and [PROTOCOL.md](PROTOCOL.md) for the separately frozen new experiment. The working
[PLAN.md](PLAN.md) is historical; the protocol and `freeze.json` define the actual study.

The new workload uses pinned cached Phi-4-mini and Qwen3-4B: 1,440 completed base outputs and
792 completed latent-control outputs, plus 16 in-run equality checks. Retrospective annotations of
5,832 prior outputs are a separate sensitivity analysis; they do not replace Phase 2.
All data are synthetic. Human validation is pending.

Progress is durable in `evidence/current-progress.json` and each `results/*/manifest.json`.
The serial supervisor queues auditing, release tests and report construction after inference.
Completion is asserted only by completed model manifests and a passing final audit; code or
an intermediate checkpoint alone is not an experimental result.

Final deliverables (computational audit passed, 131 tests passed, six-page AI visual review passed; human validation pending):

- [Full report](reports/FULL_REPORT.md) and [short report](reports/SHAREABLE.md).
- [Six-page PDF](reports/FindingNemo-Phase3.pdf), figures and exact prompt backtraces.
- Raw outputs, pre-answer arrays, patch before/after arrays, provenance and all arm effects.
- Blank human-review packet/mapping and content-bound worksheets.
- Computational audit, test receipts and explicit PDF visual-review status.

Only this Phase 3 namespace changes. No main merge, paid compute, new model downloads,
expanded network, or retry of the blocked optional viewer transfer is part of this study.
