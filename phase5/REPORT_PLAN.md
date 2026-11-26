# Pending scientific release

The experiment is running under freeze 14d52454422154d8ca8ef740c70a6f9d4071bf90.
Do not report scientific benefit before outputs and analysis exist.

Final release must distinguish:
- Engineering: actual model.norm.weight names/checksums, changed stored elements,
  proposed versus realized FP16 deltas, all other parameter hashes, tied-weight
  status, zero-edit token equality, restoration and hook-free saved-state reload.
- Fit: supervised six-candidate next-token surrogate on training features only;
  not full-vocabulary training or reasoning-only weight-space programming.
- Science: validation-only choice, fixed clean admissibility criterion, all six
  arms on identical fresh test prompts, selected-minus-random and baseline paired
  effects with descriptive intervals, motif x identical-tail interactions,
  unknown/censored bounds, clean utility and separate retention tasks.
- Scope: one prior model (Phi); no claimed improvements on excluded checkpoints,
  real retrieval rankings, harmful outputs, universal latent detector or Nemo point.
- Prompt provenance: original synthetic crossed variants, not unchanged FRV1T.

Keep old cumulative/ untouched. Revised report source/output should live in
phase5/report/ and include the earlier four phases plus two substantive weight-edit
pages, updating conclusions only from measured evidence. Prior cumulative report
commit 53974c07d24830b71ab330e6b14cf6ffa0e2d729 and its Library identity remain valid.
Use unquantized FP16/FP32 execution wording in the revision; preserve the old
manifests' terminology and checkpoint dtype facts without overwriting them.

Complete audit and tests, render and inspect every revised PDF page, then create a
new Library report from a temporary copy; verify Library readback and disclose
stored-size transformations. Commit/push/readback final scientific and report
artifacts on phase5/persistent-weight-edit; no main merge. No further inference is
needed after the fixed driver completes.

Independent pre-test review additions: do not change frozen primary analysis.
Run phase5.supplement after completion for separately labeled six-family-cluster
bootstrap sensitivity, retaining group-bootstrap primary estimates. Report realized
selected/random delta-norm discrepancies after FP16 rounding; only requested norms
are constructed equal. If interruption occurs, reconcile any half-written pairs
and unique (arm,id) keys before any resume, because the current frozen runner's
pair-level skip can otherwise append a surviving first row twice. Never restart
healthy inference.

Report preparation helper is implemented in prepare_report.py. After completion,
run audit and supplement first, commit their result receipts, then invoke the
helper so its P5C pin binds that completed Git snapshot. Build the resulting
phase5/report/build.py with the PDF authoring runtime. Its extra pages preserve
original cumulative/ and explicitly label the stored-norm discrepancies and
family-cluster sensitivity. Review pagination rather than assuming 18 pages.

The revised layout now targets 19 substantive pages: preserve 14 historical
pages, add three weight-edit pages with a measured figure, then synthesis and
evidence index. Actual rendering determines the verified page count. Update
cover/abstract, model participation, accounting, synthesis and reproduction
paths rather than merely appending pages. The prior 16-page version stays intact.

Explicit implementation limitation: the protocol asked to match/report actual
FP16 norms; the frozen implementation exactly normalizes requested FP32 deltas
and reports, but does not iteratively equalize, rounded stored norms. Quantify
this discrepancy. Do not rewrite the frozen protocol or call stored norms exact.
