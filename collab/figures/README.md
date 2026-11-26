# collab/figures — publication figures for the statistics-strengthening pass

Hand-written SVG (1200×675, no matplotlib) in the author's house style
(`figures/summary/make_charts.py`): same fonts, palette, `doc()` frame, and 95% CIs
rendered as whiskers. The shared primitives live in `svgkit.py` (copied from his
`make_charts.py`, not imported — importing it would rewrite his six SVGs as a side
effect). Every number is hard-coded from a committed file in `collab/stats/` or
`collab/experiments/`, with an inline `# source:` comment; nothing is invented.

Rebuild everything (use a CPU analysis venv python — numpy only is needed; create your
own, e.g. `python -m venv .venv`, and substitute `./.venv/bin/python` for `python` below):

```bash
# the 5 stats figures (real numbers)
python -B collab/figures/make_figures.py collab/figures
# the technique×model heatmap (MOCK until phase7 runs on an A100)
python -B collab/figures/make_heatmap.py --make-mock --out collab/figures
```

## Files

| File | What it is |
|---|---|
| `svgkit.py` | Shared house-style SVG primitives (palette, `t/r/ln/whisker/hwhisker/legend/doc`). |
| `make_figures.py` | Generates the five stats figures below from the committed `collab/stats/` CSVs. |
| `make_heatmap.py` | Generates the technique×model ASR heatmap the project never had (details below). |
| `mock_phase7_cells.jsonl` | **MOCK** phase7 cells — synthetic rows pushed through the real `io_schema.aggregate_cell`. Not measurements. |
| `*.svg` | The rendered figures. |

## The five stats figures

| Figure | Shows | Source (committed) | Where it belongs |
|---|---|---|---|
| `fig-corrected-effects.svg` | The 13-cell primary-confirmatory family, each with its 95% bootstrap CI and (same-family) Holm/BH verdict: 3 attacks strengthen, all 8 intervention-vs-random contrasts are null, 2 framing contrasts survive. | `collab/stats/paired_tests.csv`, `multiplicity_corrected.csv` | Results — the headline "what survives correction" figure (paper Fig 1 / poster centre). |
| `fig-random-direction-null.svg` | Where the real failure direction falls in a 100-random-direction null: pooled it beats ~98% of random directions; within stress it is indistinguishable from random — so it is an attack-presence direction. | `collab/stats/random_direction_representational_null.csv` | Results — the "detector = attack-presence" mechanism claim (STATS-REPORT §B3). |
| `fig-probe-selectivity.svg` | Latent vs text vs stress-flag AUROC, plus the latent−flag and latent−text differences with CIs; latent−text includes 0 for all three models. | `collab/stats/probe_vs_stressflag.csv`, `probe_selectivity.csv` | Results — the probe-nuance / "no edge over the words" point (STATS-REPORT §B4). |
| `fig-mde.svg` | Minimum detectable effect (80% power) vs the observed effect per null; observed effects sit far below what each design could catch. | `collab/stats/minimum_detectable_effect.csv` (observed joined by exact key from `paired_tests.csv`) | Limitations — the "null is power-limited, not absence" point (STATS-REPORT §B5). |
| `fig-framing.svg` | Phase-4 story-framing drop (−50 pp, robust across corrections) vs the Phase-5 interaction (−25 pp, replicates in size but significance is family-dependent). | `collab/stats/wilson_intervals.csv`, `paired_pvalues.csv`, `multiplicity_corrected.csv` | Results — the one genuinely weakened claim; the "robust attack, fragile replication" pair (STATS-REPORT §B1/B2, poster right). |

## The heatmap: `make_heatmap.py`

Rows = the 12 UT-* techniques, columns = the 7 pinned models (`models-phase7.json`),
each cell = hardened-detector ASR over clean-capable items with its 95% Wilson CI and
denominator `n`. Colourblind-safe sequential ramp (ColorBrewer *Blues*, single-hue,
hex stops lifted from matplotlib). `N/A` (grey, hatched) is drawn distinctly from 0%
for recon techniques (UT-PRIV-PROBE, no payload) and for models with 0 clean-capable
items (e.g. SmolLM2-135M / TinyLlama, 0/48 clean in Phase 1).

**Inputs — one loader, two sources:**
- `--run-dir phase7/results/<run-id>` — **REAL**: reads each `<model>/cells.json`
  (`cells[tid]["hardened"]["asr"]`), the format `run_phase7.py` writes and
  README-phase7 §6 documents.
- `--cells-jsonl FILE` — a pre-flattened per-cell JSONL (one `(model, technique)` cell
  per line, carrying the same `io_schema.aggregate_cell` payload under `hardened`).

**Why MOCK:** real phase7 ASRs need an A100 + vLLM and do not exist yet. `--make-mock`
builds `mock_phase7_cells.jsonl` by running **synthetic** per-item rows through the
**real** `collab/experiments/io_schema.py:aggregate_cell`, so the Wilson intervals,
identification bounds and N/A handling are computed by the author's own code — only the
success counts are fabricated. Any cell flagged `"mock": true` stamps a red **MOCK**
banner on the SVG. `heatmap-phase7-MOCK.svg` is plumbing-validation only, **not data.**

**Re-run on real results (no code change):**
```bash
python collab/figures/make_heatmap.py --run-dir phase7/results/run-phase7-001 \
       --out collab/figures --name heatmap-phase7.svg
```
Where it belongs: the project's missing centrepiece — the technique×model attack-surface
map (paper Fig 2 / poster hero), once phase7 has run.

## Honesty notes
- Numbers come only from committed `collab/stats/` and `collab/experiments/` files.
- The heatmap SVG shipped here is MOCK and labelled as such on its face.
- `fig-corrected-effects` labels the P1–P3 primary tags as the analyst's reading (not a
  pre-registration); P4/P5 tags are verbatim from the author's PROTOCOLs.
- `fig-framing` Panel B shows the Phase-5 interaction as a single dot-whisker + significance ladder, not his 2x2 grid: only the stress cell (16/24) is in a committed CSV, so the 2x2 is left undrawn rather than reconstructed from uncommitted numbers.
- Additive only: nothing outside `collab/figures/` was modified.
