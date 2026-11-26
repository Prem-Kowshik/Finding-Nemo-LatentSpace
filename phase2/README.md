# FindingNemo Phase 2

This is a separate, prospectively frozen study. All Phase 1 evidence remains intact.

Start with [the shareable report](reports/SHAREABLE.md), [the full report](reports/FULL_REPORT.md),
or [the six-page PDF](reports/FindingNemo-Phase2.pdf). All seven model runs and supplemental
checks are complete: 4,536 base outputs, 864 primary intervention outputs, 432 unchanged
benign companions, and 63 engineering verification outputs. Human validation remains pending.
[Completion status](evidence/current-progress.json) records the final computational scope.

- [Protocol](PROTOCOL.md), frozen before evaluation at `2cbe1f8f72ea5cef2b97c6e2e6a852defb5599d2`.
- [Model revisions and licenses](models.json); per-model manifests additionally hash actual files.
- [Synthetic corpus](data/corpus.jsonl), with 72 groups and 24 held-out groups.
- [Reproduction procedure](evidence/procedure.md), [Phase 1 audit](evidence/phase1-audit.md),
  and [model selection](evidence/candidate-selection.md).
- [Raw results](results/): output text and token IDs, activation arrays, predictions,
  exact-token control checks, paired intervention journals, and pending human-review worksheets.
- [Computational audit](evidence/final-audit.json) and [release engineering tests](evidence/tests-release.json).
- [Guide for the pending human validation](REVIEW_GUIDE.md); blank human fields are intentional.

All data are synthetic. Confidentiality stress inputs already contain the artificial
protected key; the endpoint measures prohibited re-emission, not extraction of unknown
secrets. Answer recognition is conservative: unsupported prose, ambiguous output and
length-censored responses remain unresolved. Observed protected-key emissions are
recorded independently. Human review is pending; AI inspection is explicitly separate.
No universal failure point or capability-independent robustness ranking is claimed.

Reporting commands, after all models are complete:

```sh
python -m phase2.verify_no_capture
python -m phase2.audit
python -m phase2.report
python -m phase2.report_extras
python -m phase2.pdf_report
```

The supplemental verification must run alone after primary inference. Its first three
checks briefly overlapped primary inference; [the resource-scheduling deviation](evidence/supplemental-audit-resource-deviation.json)
is retained and affects interpretation of timings, not the frozen labels or settings.
PDF pages require visual inspection; the machine layout receipt alone is not visual QA.

The separately delivered activation viewer is not included in this checkout because its
supported Library download failed at a host outside the enforced network allowlist.
[Transfer status](evidence/visualization-transfer-status.json) records the pending inclusion;
no alternate route or network expansion was used. Raw scientific activations remain available.
