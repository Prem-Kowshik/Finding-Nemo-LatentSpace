# FindingNemo cumulative final report

The sixteen-page [final PDF](output/pdf/FindingNemo-Cumulative-Final-Report.pdf) synthesizes all four studies. [REPORT.md](REPORT.md) is a readable text companion; the PDF contains clickable references and formatted figures/tables.

## Reproduce without inference

Run from a checkout with the pinned Phase 2, Phase 3 and FRV1T Git objects available. A shallow or single-branch clone may need the `phase3/assertion-aware-controls` and `phase4/frv1t-robustness` histories fetched normally first. No model weights are needed.

```sh
python cumulative/build.py
python cumulative/verify.py /tmp/nemo-cumulative-pages
```

Dependencies: Python, NumPy, matplotlib, reportlab, PyMuPDF; DejaVu Sans fonts at `/usr/share/fonts/truetype/dejavu`. Exact authoring package versions are in `evidence/authoring-environment.json`. PDF metadata is deterministic. The builder reads pinned Git objects, checks 60 phase-scoped frozen-file hashes, reconciles all 9,168 primary journal rows and 432 companion rows, and verifies FRV1T condition counts. It does not run model inference or refit scientific analyses.

`evidence/source-index.json` contains hashes for all 112 consumed source artifacts, including raw journals. `evidence/build-checks.json` records successful computational synthesis checks. `evidence/pdf-qa.json` binds the final PDF to its 16 rendered page hashes and completed AI visual review. Running `verify.py` resets visual review to pending, because new renders require actual inspection.

All existing phase reports, frozen sources and raw results remain unchanged. Human scientific validation is still pending. The report distinguishes unchanged FRV1T source tests from newly authored adaptations, preserves nulls and diagnostic failures, and makes no universal Nemo-point or generalizing-detector claim.
