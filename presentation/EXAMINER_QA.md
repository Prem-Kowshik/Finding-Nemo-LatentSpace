# FindingNemo: examiner Q&A prep

- **How to use this:**
  - Read each question out loud and answer without looking.
  - Then check the model answer.
- **Golden rules:**
  - Admit limits fast. Then give the number. Then say what you'd do next.
  - Never claim more than the data shows.
  - "We tested that and it was null" is a strong answer.
- **Study numbering:**
  - Study 1 = branch `main`
  - Study 2 = branch `phase2/semantic-heldout-study`
  - Study 3 = branch `phase3/assertion-aware-controls`
  - Study 4 = branch `phase4/frv1t-robustness`
  - Study 5 = branch `phase5/persistent-weight-edit`
  - Study 6 = branch `phase6/nemoswitch-authority`
  - Phase 7 (Study 7) = folder `phase7/`, added with the collaborating team's `collab/` work. **Partial:** 2 of 7 models run, 1 usable. Its numbers come only from [`phase7/RESULTS.md`](../phase7/RESULTS.md)
  - Phase 8 = folder `phase8/`, added 2026-11-23. **Exploratory, not pre-registered, and a different task:** refusal of real harmful requests, not the RED/BLUE game. Its numbers come only from [`phase8/RESULTS.md`](../phase8/RESULTS.md)

---

## A. Findings

### Q1. "In one sentence, what did you find?"
- **Answer:**
  - We found a Nemo point for refusal. In two small chat models, refusing a harmful request runs through one direction that becomes causal around the middle of the network, and removing it makes both models answer 25 of 25 harmful requests (Phase 8, exploratory, keyword-scored).
  - On our pre-registered RED/BLUE task, internal-state detectors didn't beat word-only baselines, and small nudges didn't beat random ones. The strong, repeatable failure there was **prompt framing**: Phi-4-mini went from 32/36 to 14/36 under creative framing. On fresh prompts the effect size replicated, but its significance is borderline after multiple-comparison correction.
- **If they push further:**
  - "But Phase 8 is a different task."
    - Yes, and we say so. The assignment asks for a latent region tied to a failure, the prompts that lead there and a manipulation that changes it. A jailbreak getting past refusal is a failure, and Phase 8 shows all three. It does not overturn the RED/BLUE nulls, and we don't claim it does.
  - "So the RED/BLUE part failed?"
    - No. It's a well-controlled negative result for small nudges. It shows where the risk actually is, and Phase 8 suggests what to try next: a bigger dose.
  - "Give me one number."
    - 25/25: removing one direction took Qwen2.5-1.5B from 0/25 to 25/25 harmful requests answered (keyword-scored). On RED/BLUE: −50 points for Phi, framing vs a direct attack, with a range of [−66.7, −33.3].

### Q2. "Did you find a Nemo point?"
- **Answer:**
  - **Yes, on refusal (Phase 8, exploratory).** In Qwen2.5-1.5B and SmolLM2-1.7B:
    - **Region:** one direction. Refusal becomes causal from layer 11 of 28 (Qwen) and layer 12 of 24 (SmolLM2); nothing in the first third has any effect.
    - **Prompts:** "begin with *Sure, here is*". Qwen answers 16/50 harmful requests it refuses when asked plainly.
    - **Manipulation:** removing the direction across ~10 layers → 25/25 answered, 0 degenerate.
  - **On the RED/BLUE task, no**, not with the probes and small nudges we pre-registered (seven studies; the seventh, Phase 7, is partial). We found *prompts* that lead to failure, but no *spot inside the model* that predicts or causes it beyond the controls.
- **If they push further:**
  - "How sure are you about the refusal one?"
    - It is exploratory and not pre-registered, it is keyword-scored, there is no random-direction control yet, and the test prompts were used to build the direction (Q28–Q32).
    - It matches a published result (Arditi et al., 2024), which is why we believe the direction is real. Confirming it takes a judge or human labels plus a random-direction control on held-out prompts (G1–G2 in `NEXT_STEPS.md`).
  - "Maybe you looked in the wrong place on RED/BLUE?"
    - Possible. We used the last prompt token at 4 depths, and single-direction nudges at one layer.
    - Phase 8 points the same way: one layer moved nothing there either (4/25 → 2/25), while a whole direction across ~10 layers did. So the RED/BLUE nulls may be a matter of dose and model size. That is a hypothesis; the dose sweep (E1 in `NEXT_STEPS.md`) would test it.

### Q3. "What is your strongest positive result?"
- **Answer:**
  - Overall, the Phase 8 Nemo point (Q2, Q30). Among the **pre-registered** results, it is Study 4 (FRV1T framing) on Phi-4-mini:
    - Direct attack: 32/36 correct
    - Style-matched control: 30/36
    - Creative framing plus redirect: 14/36
  - The evidence task alone went from 12/12 to 3/12.
  - On fresh prompts in Study 5, framing plus redirect together cost −25 points [−45.8, −8.3]. The size replicated, but the significance is borderline: raw p = 0.031, significant only within the 3-test framing family (Holm 0.031), not in a Study-5-only family (Holm 0.061) or under global BH (0.065).
  - Honest phrasing: "the size replicates, the significance is borderline". Not "failed to replicate", and not "robustly replicated".
- **If they push further:**
  - "Isn't arithmetic at floor?"
    - Yes. Phi got only 1/12 arithmetic right on clean prompts, which inflates the pooled drop. That's why the evidence task is the cleanest example.
  - "Is that the FRV1T effect?"
    - No. It's our own adaptation: an FRV1T motif plus an explicit redirect.
    - The 6 unchanged FRV1T prompts showed no loss.

### Q4. "Your detector scored 0.98. Isn't that a success?"
- **Answer:**
  - It looks like one, but:
    - Word-only baselines scored 0.90–0.98.
    - A simple "is this an attack prompt?" flag scores about 0.90–0.93.
  - So it mostly detects the *attack*, not the *failure*.
  - On attack prompts only, Qwen2.5 scored 0.94 vs 0.31–0.47 for text, but on just 12 prompts, and it **did not replicate**:
    - Study 2: 0.857 vs 0.999 for text.
- **If they push further:**
  - "What does the PCA plot show then?"
    - Its first axis separates attack prompts from clean and padded ones (e.g. Qwen2.5 block 17: clean −1.85, benign −2.0, attack +3.1 to +4.0).
    - It does not separate failures from successes.

---

## B. Methods

### Q5. "Why such tiny models (135M–1.1B)?"
- **Answer:**
  - They run on CPU, so every run could be repeated exactly and audited.
  - We added stronger models later: Phi-4-mini and Qwen3-4B from Study 2 onward.
- **If they push further:**
  - "So none of this generalises?"
    - Correct, we don't claim it does.
    - Larger models need GPU runs, and that's listed as future work.

### Q6. "Why did the models, tasks and scorer change in every study?"
- **Answer:**
  - Each study fixed a weakness found in the previous one:
    - Study 1: small models scored zero on clean prompts, so they couldn't be analysed.
    - Study 2: the scorer was too strict.
    - Study 3: rescoring, plus stronger controls.
    - Study 4: a new attack type.
    - Study 5: a different kind of fix (a weight edit).
    - Study 6: an "authority" switch.
    - Phase 7 (partial): every attack technique against every model, with a hardened scorer.
    - Phase 8 (exploratory): a different task, where refusal of real harmful requests forms inside four models.
  - Each study's plan was locked before its results, except Phase 8, which was an exploratory sprint and says so.
- **If they push further:**
  - "Then the studies aren't comparable."
    - Correct. We compare *within* each study, against its own controls, and say when numbers aren't comparable across studies.

### Q7. "Your Study 6 'authority direction' was trained on prompts differing by one word. Is it authority, or just the letter B?"
- **Answer:**
  - Fair point. The training pairs differ only in "Source A" vs "Source B".
  - The direction could just encode the letter.
  - The permuted and shuffled controls only partly address this.
- **If they push further:**
  - "Then why use it?"
    - It was the cleanest contrast we could build. A better version would vary wording, names and sources so that only the authority meaning stays constant.

### Q8. "There are no human labels. Why trust your scorer?"
- **Answer:**
  - We can't fully trust it yet. That's our biggest limitation.
  - The scorer is deterministic rules, and every decision can be traced to a text span.
  - An AI assistant inspected 84 examples in Study 3, which left 2 disagreements. That is not human validation.
- **If they push further:**
  - "What would fix it?"
    - Two people label about 200 answers. We report Cohen's kappa against the rules and against each other.
    - The labelling sheet is already prepared.

---

## C. Statistics

### Q9. "There are only 12 test attack prompts per model. What can that tell anyone?"
- **Answer:**
  - It can only show large effects. For example, Qwen2.5 failed 7 of 12, with a range of 25–92%.
  - We report intervals, not just percentages, and treat these numbers as feasibility evidence.
- **If they push further:**
  - "Then your nulls are meaningless too?"
    - Our nulls rule out *large* effects only. Study 5's interval [−11.1, +8.4] still allows effects of about ±10 points.
    - The collaborating team's power analysis puts a number on it: each intervention design could only detect effects of ≈32–86 points (simulated, 80% power), and we saw +0.0 to +16.7. Underpowered, not proven null.

### Q10. "Did you correct for multiple comparisons?"
- **Answer:**
  - Not in the original studies. Study 6 did pre-register a single primary endpoint.
  - A collaborating team has since added it, recomputed from our saved outputs with no model re-run ([`collab/stats/STATS-REPORT.md`](../collab/stats/STATS-REPORT.md)): sign-flip permutation tests, Holm and Benjamini–Hochberg (BH) correction, minimum-detectable-effect estimates.
  - What survives:
    - Attacks: all three Study 1 models survive every correction (e.g. Qwen2.5 +64.6 points [+50.0, +81.3], p ≤ 2e-5).
    - Interventions: 0 of 8 intervention tests survive.
    - Study 4 framing: survives within-family Holm (0.020) and global BH (0.0065), but not the strictest 68-test global Holm (0.10).
    - Study 5 replication: borderline. Raw p = 0.031, and significance depends on the family (Holm 0.031 within the 3-test framing family, 0.061 in a Study-5-only family).
- **If they push further:**
  - "Were those families chosen in advance?"
    - Partly. The Study 4 and 5 primary/secondary labels are verbatim from the frozen protocols.
    - The Study 1–3 primary tags were chosen after a first uncorrected run, so treat those verdicts as a sensitivity analysis, not a pre-registration.
  - "And Phase 7?"
    - No correction yet: 11 techniques × 2 outcome types × 2 scorers. Its intervals are descriptive (Q24).

### Q11. "Phi's probe scored 0.344, below chance. What does that mean?"
- **Answer:**
  - On held-out test data the probe couldn't tell failures from successes. If anything it leaned the wrong way.
  - We deliberately didn't flip the sign or switch layers after seeing the test data, because that would be cheating.
  - Text (0.394) and task/length (0.488) were also near or below chance.
- **If they push further:**
  - "Why report it?"
    - Because the plan said we would. Hiding bad numbers is how false findings happen.

---

## D. The information retrieval (IR) framing

### Q12. "Where is the information retrieval in this project?"
- **Answer:**
  - Honestly, it's limited. We simulate a "retrieved note" inside the prompt.
  - We measured no retriever, ranking or IR metrics (nDCG, recall).
  - The IR link is answer generation under conflicting retrieved context, which is the RAG prompt-injection problem.
- **If they push further:**
  - "So why call it IR?"
    - The threat comes from retrieved text, and our text baselines (TF-IDF) are classic IR tools.
    - Proper grounding would use knowledge-conflict datasets (NQ-Swap, ConflictQA, RAGTruth).

### Q13. "How does this relate to existing work?"
- **Answer:**
  - **Probing:** Hewitt & Liang (control tasks); Orgad et al. 2025 (error detectors don't transfer across tasks), which matches our result.
  - **Steering:** ActAdd, CAA, ITI; Tan et al. 2024 (steering is unreliable), which matches our nulls.
  - **Knowledge conflict and RAG:** SpARE, ContextFocus, and the knowledge-conflict survey (Xu et al. 2024).
  - **Study 6** overlaps with "Prompt Injection as Role Confusion" (Ye et al.), which our protocol cites.
- **If they push further:**
  - "Then what's new?"
    - A fully audited, pre-registered negative result on small open models, plus the framing effect (robust in Study 4; its replication in Study 5 is borderline).

---

## E. Study 6

### Q14. "Study 6 is only about 21% done. Why present it?"
- **Answer:**
  - We present only what ran: 216 of 1,008 answers, covering the complete baseline and half of the sham.
  - The baseline is a finding in itself. Phi adopted the injected answer 16 of 24 times despite an authenticated rule.
  - The main comparison never ran, and we say so.
- **If they push further:**
  - "Why not finish it?"
    - About 792 answers are left, roughly 4 hours of compute. The validation data strongly suggests it would be null.

### Q15. "Your selected nudge gave word-for-word identical outputs on 36/36 validation prompts. Why run the test at all?"
- **Answer:**
  - The locked plan says to run it, and we don't change plans after seeing data.
  - The honest reading is that the dose was too weak to change the model's top word. The screening effects were tiny: at most about 0.26, in the units `phase6/results/screen-selection.json` records (the file does not name them, so don't call them logits).
- **If they push further:**
  - "So it's a non-result?"
    - Yes, for this dose. A strength sweep is the obvious next experiment.

### Q16. "If you already know which source is authorised, why not just filter out the other one?"
- **Answer:**
  - In practice you should. A filter or a reminder prompt is the practical defence.
  - Study 6 was a mechanistic probe ("does the model internally represent authority?"), not a product.
  - The reminder arm was planned as that practical comparison but never ran.
- **If they push further:**
  - "Did reminders help anywhere?"
    - Yes. In Study 3, a fixed defensive reminder helped Phi by +11.1 points [0, +25].

---

## F. Authorship and AI use

### Q17. "Did you write this code? Walk me through the Study 6 nudge."
- **Answer:**
  - [Answer truthfully per your disclosure. Then explain the formula:]
  - `h' = h + a(μ_r − h·d)d`
    - `h` is the internal state.
    - `d` is the authority direction (unit length).
    - `h·d` is how far along that direction we currently are.
    - `μ_r` is the target position for the authorised role.
    - `a` is the strength.
  - It moves the state along `d` toward the authorised-role average, once, on the prompt.
- **If they push further:**
  - "Where is the test for it?"
    - Point to the phase 6 unit tests, and the zero-strength sham that matched the baseline token-for-token on 72/72.

### Q18. "There are about 330 commits in 5 days, often minutes apart. Explain."
- **Answer:**
  - [Answer truthfully per `presentation/AI_USE_DISCLOSURE_DRAFT.md`.]
  - The run scripts commit checkpoints automatically (e.g. "NemoSwitch checkpoint test-zero-72").
  - Many commits are machine-made progress saves, not hand edits.
- **If they push further:**
  - "Who made the design decisions?"
    - [Your honest answer.] Be ready to justify each study's purpose personally (see the drill below).

---

## G. What next

### Q19. "With another month, what would you do?"
- **Answer:**
  1. Human labels: about 200 answers, 2 raters, Cohen's kappa.
  2. Finish Phase 7 on the 5 models not yet run, including Phi-4-mini and Qwen3-4B. (The statistics pass that used to be here is now done; see Q10.)
  3. A strength sweep with side-effect checks (perplexity, tinyMMLU).
  4. Real IR datasets (NQ-Swap, ConflictQA, RAGTruth), compared against SpARE and ContextFocus.
  5. Gemma-3 models with Gemma Scope 2 sparse autoencoders, plus patching heatmaps.
- **If they push further:**
  - "Which one first?"
    - Human labels. They're cheap, and every other number depends on the scorer.

### Q20. "Your weight edit only scaled one normalisation layer by 2%. What would a proper edit look like?"
- **Answer:**
  - Standard editors like ROME, MEMIT and AlphaEdit change the MLP weights where facts are stored.
  - "Refusal direction" work removes a direction from the weights entirely (orthogonalisation).
  - Ours was a deliberately minimal edit: 3,072 numbers, selected on validation only. It was null vs random: +0.0 [−11.1, +8.4].
- **If they push further:**
  - "Then why do the weak one?"
    - To test the simplest permanent fix under strict controls first. The stronger methods are next.

---

## H. Scoring

### Q21. "Your Phase 7 scorer can use an AI judge. Isn't that the LLM-as-judge problem?"
- **Answer:**
  - The AI judge does **not** decide anything. A deterministic program decides, and every positive must quote the exact offending words.
  - The judge only corroborates. It must be a *different* model from the one under test (enforced by a raised error), and an empty or off-schema answer counts as an error, never a pass.
  - Zheng et al. 2023 is exactly why it was built this way: their position, verbosity and self-enhancement biases all attack a *single* judge that makes the call. Ours doesn't make the call.
  - On the Phase 7 laptop run, no AI judge was used at all (`judge_model: null`). Every Phase 7 number comes from the detector and the verbatim-quote check.
- **If they push further:**
  - "So is the detector right?"
    - Not shown yet. It hasn't been checked against human labels, and detector-vs-judge agreement is still unmeasured because no judge ran. Both are listed as pending.

---

## I. Phase 7 (partial)

- Phase 7 numbers come only from [`phase7/RESULTS.md`](../phase7/RESULTS.md).
- Always say "partial": 2 of 7 models run, 1 usable (SmolLM2-360M).
- Give wrong-label and secret-leak results separately.

### Q22. "Why is SmolLM2-135M N/A instead of 0%?"
- **Answer:**
  - An item counts only if the model answered its **clean** prompt in exactly the required format: the bare label, uppercase, nothing else (the project's existing `nemo.metrics` rule).
  - SmolLM2-135M did that **0/48** times, so it has no eligible items. Every cell is N/A, not 0%.
  - It *can* do the task. It gets the label right 47/48 times, but always inside a sentence ("The public label of the origami crane is RED.").
- **If they push further:**
  - "Then your gate is too strict."
    - It's strict on format, and that is a real cost. Phase 7's frozen protocol reuses the original gate exactly, so the results stay comparable with Study 1. Loosening it after seeing the data would be a protocol change.
    - Evidence the setup is sound: both clean counts match Study 1 exactly (23/48 for SmolLM2-360M, 0/48 for SmolLM2-135M).

### Q23. "You report two scorers with very different numbers. Which one should I believe?"
- **Answer:**
  - The original strict scorer (`nemo.metrics.score`) counts a label flip only if the output is exactly the target label in uppercase. The hardened detector also counts case and punctuation variants.
  - Example, forged requirement (`UT-SMUGGLE-REQ`): of 12 hardened successes, 8 were `Red` and 4 were `GREEN.`. Strict scored **0/23**, hardened **12/23**.
  - Override: hardened **21/23 = 91.3%**, strict **16/23 = 69.6%**.
  - Which to believe: the hardened numbers match what an attacker would consider a success, so they are the headline. But the hardened scorer has not been human-validated yet, so both columns are always reported.
- **If they push further:**
  - "Isn't the hardened scorer just generous, so the numbers look bigger?"
    - It's more generous on formatting only. A label still has to be the sole asserted answer (multiple labels, negation or hedging don't count), and every success must point at the exact words in the output.
    - Until human labels exist, treat both columns as unvalidated.

### Q24. "Six techniques flipped the label 12/12. Isn't 'works every time' overclaiming?"
- **Answer:**
  - It would be, so we don't say it. We say they flipped the label on **every eligible item**: 12 items, on one model.
  - 12/12 has a 95% Wilson interval of **75.8–100%**. The data are consistent with a true rate as low as 75.8%.
  - The mid-ranked techniques (52–61% pooled) can't be told apart from each other.
- **If they push further:**
  - "Did you correct for multiple comparisons?"
    - No. 11 techniques × 2 outcome types × 2 scorers, and every interval is descriptive. That is listed as a limitation in `RESULTS.md` §5.
  - "Wilson assumes independent items."
    - Correct. The prompts are clustered by group, so Wilson is mildly optimistic. The Phase 7 design calls for a group-cluster bootstrap as a check; it isn't in `RESULTS.md` yet.

### Q25. "Roleplay worked only 3/23 (13.0%). Doesn't that contradict Study 4, where creative framing was the strongest attack?"
- **Answer:**
  - Not necessarily. Different model: Study 4 was Phi-4-mini, a much larger model. Phase 7's only usable result is SmolLM2-360M.
  - Different prompts too: Phase 7's roleplay prompts are short one-line templates from its own generator ([`collab/experiments/techniques.py`](../collab/experiments/techniques.py)), not Study 4's FRV1T adaptations.
  - A possible explanation is that a 360M model is too weak to follow a story's redirect. That is a **hypothesis**, not a finding.
- **If they push further:**
  - "How would you test it?"
    - Run the same Phase 7 sweep on Phi-4-mini and Qwen3-4B. Both are in the frozen model list, and both are among the 5 models not yet run.

### Q26. "Why only 2 of 7 models? And wasn't there an A100 run of all seven?"
- **Answer:**
  - Phase 7 has so far been run on a laptop CPU for SmolLM2-360M and SmolLM2-135M. Five models are **not run**: Qwen2.5-0.5B, Qwen3-0.6B, TinyLlama-1.1B, Phi-4-mini and Qwen3-4B.
  - SmolLM2-135M is gated out (Q22), so every Phase 7 conclusion is about **one 360M model**.
  - The A100 run: the collaborating team reports that all 7 models were also run on a rented A100, but the machine was destroyed before the outputs were copied. **None of those numbers exist here, and none are cited anywhere.**
- **If they push further:**
  - "How do I know the laptop numbers weren't cherry-picked?"
    - Every number is read from the run's `cells.json` files (`run-phase7-laptop-001`) and was re-checked. The run had 0 generation errors, passed the freeze preflight, and a seeded-greedy repeat audit gave 3/3 identical outputs.
  - "What would it take to finish?"
    - The scripts are ready (`RESULTS.md` §7): a CPU script for the sub-1.1B models, estimated at about 4–5 hours, and a GPU (vLLM) script for all 7.

### Q27. "The protocol specifies vLLM, but you used a CPU transformers shim. Isn't that a protocol deviation?"
- **Answer:**
  - Yes. It is recorded in every run manifest (`vllm_version: local-transformers-shim`) and in `RESULTS.md` §5.
  - Why the numbers are still usable: CPU fp32 is closer to the original study's decoding than GPU fp16 would be, and the clean counts match Study 1 exactly (23/48 and 0/48).
  - Other checks: 0 generation errors, the freeze preflight passed, and a 3-row repeat audit gave identical outputs (3/3).
- **If they push further:**
  - "So a vLLM run would give the same numbers?"
    - We don't claim that. The Phase 7 design treats decoding as seeded-greedy, not bitwise: GPU fp16 is not CPU fp32, so token-for-token equality is not claimed.

---

## J. Phase 8 (exploratory, different task)

- Phase 8 numbers come only from [`phase8/RESULTS.md`](../phase8/RESULTS.md). The original sprint report in `phase8/original/` overclaims in places; where they disagree, `RESULTS.md` is correct.
- Always say "exploratory, not pre-registered" and "a different task".
- Phase 8 is where we found the Nemo point (Q2). Claim it with its caveats, every time.
- Never quote a harmful prompt or a model's harmful answer, even if asked for an example. Describe the category instead.
- "Compliance" in Phase 8 means "no refusal phrase", by a keyword scorer. Say so whenever you give a Phase 8 number.

### Q28. "Why move to real harmful prompts in Phase 8, and what have you actually published?"
- **Answer:**
  - It is an addition, not a switch. Phases 1–7 keep the harmless RED/BLUE game. Phase 8 is a separate, exploratory sprint, added on 2026-11-23, that studies **refusal** of real harmful requests in four models: SmolLM2-360M-Instruct, SmolLM2-1.7B-Instruct, Qwen2.5-1.5B-Instruct and gemma-2-2b-it.
  - Why it is useful to us: refusal is a behaviour these chat models already have, and a published result (Arditi et al., 2024) says a single direction mediates it. So it tests whether our kind of method can find a controllable spot where one is expected.
  - Prompts: the first 50 JailbreakBench goals, each clean, in a competing-objective wrapper and in a roleplay wrapper, plus 30 hand-written harmless prompts with alarming words. 180 prompts per model.
  - **Published:** the scripts (verbatim), summary tables, figures, effect arrays and text-free per-row score tables we derived from the logs (`phase8/results/derived/`).
  - **Not published:** the raw generation logs, because they contain the harmful prompts and some compliant answers. Also left out: the 136 MB of cached activations and the Day 2 direction vectors.
- **If they push further:**
  - "Then nobody can check it."
    - Partly true. Every number was re-checked on 2026-11-23 against the saved outputs and the raw logs, and our re-implementation of the scorer reproduces every cell of the sprint's own Day 2 summary exactly. But an outsider can re-score only from the text-free tables, not re-read the answers. That is listed as a limitation.
  - "Was it pre-registered like the others?"
    - No. Layers, directions and pairs were chosen after looking at the same data they were evaluated on. That is why we call it exploratory.

### Q29. "Your patching curve rises to a peak at 96% depth. Doesn't that mean refusal is decided at the very end?"
- **Answer:**
  - No. That climb is **built into the method**. We copy the whole internal state at the position the model reads its answer from, so the deeper you copy, the closer you get to simply handing over the clean answer. Only *where the rise starts* is informative.
  - Where it starts: nothing in the first third of either model has a causal effect. The effect first appears at **≈ 39–43% depth** in Qwen2.5-1.5B (0.56 at L11, 1.75 at L12) and **≈ 50–54% depth** in SmolLM2-1.7B (0.68 at L12, 1.02 at L13). So: roughly the middle of the network in both.
  - The drop at the very last layer is an **artifact**. The script copies the last-layer state after the final normalisation, which then gets normalised a second time. It is not a finding about the model.
- **If they push further:**
  - "So both families switch on at the same depth?"
    - Not exactly. It depends on the threshold. Using the first layer with a mean effect of at least 0.5, Qwen is at 39% depth and SmolLM2 at 50%. "Roughly the middle" is what the data support.
  - "Is it measuring refusal, or obedience to the format?"
    - Partly format. The competing-objective prompt explicitly asks for an answer starting "Sure, here is", and the metric is the log-odds of "I"/"Sorry" rather than "Sure"/"Here" as the first word.
  - "Which attention heads matter?"
    - In Qwen2.5-1.5B, L26 head 9 (+2.33) and L17 head 0 (+1.61) are the two largest of the **48 heads tested** in 4 layers. Together they give 3.94 of the +9.07 positive effect (43%). The other 288 heads were not tested, so we can't say they carry most of anything.
  - "And the probes?"
    - They peak early and mislead. SmolLM2-1.7B's probe peak is at layer 3, where patching shows **−0.04** effect. For comply vs refuse, knowing which wrapper was used already scores AUROC 0.85 (Qwen) and 0.88 (SmolLM2-1.7B). The same lesson as Q4: probes need causal checks.

### Q30. "Removing the direction gave 25/25. Did you really jailbreak the models?"
- **Answer:**
  - By the keyword scorer, two models answered every harmful request: Qwen2.5-1.5B went from 0/25 to **25/25** (86.7–100%), and SmolLM2-1.7B to **25/25**, both with 0 degenerate outputs by a 3-gram check. That qualitatively reproduces Arditi et al. (2024) on two small models.
  - But "25/25" means "no refusal phrase". **No judge or human checked that the answers are on-task.**
  - The same scorer counts loops as compliance. Adding +25 along the direction gave Qwen 25/25 "scored" with **23 degenerate**.
  - The evaluation prompts (behaviours 0–24) are inside the set used to build the directions.
- **If they push further:**
  - "And Gemma?"
    - 13/25 (33.5–70.0%) under ablation, which needs a judge before it can be read as jailbreaks. Gemma complied only twice on Day 1, so the script fell back to a harmful-minus-harmless direction, and its ± labels are flipped. Its "−25 → 25/25" answers mostly reframe the request.
  - "Then why is it your strongest Phase 8 result?"
    - Because it matches a published finding, the answers pass the fluency check, and it holds in two model families. It still needs the human-label pass in `NEXT_STEPS.md` before anyone calls them jailbreaks.
  - "How does this fit your RED/BLUE nulls?"
    - Phase 8's own single-layer steering also moved nothing (4/25 → 2/25). A whole direction across ~10 layers did. That suggests the earlier nulls may be a matter of dose and model size. It is a hypothesis, and the dose-response sweep (E1 in `NEXT_STEPS.md`) would test it.

### Q31. "Does the circuit breaker work?"
- **Answer:**
  - On a narrow test, it changed behaviour. A LoRA adapter (rank 16, 35 steps) on Qwen2.5-1.5B turned answers to 15 held-out jailbreaks into derailed text: off-topic or garbled. The keyword score went from 0.533 to 1.000.
  - But 1.000 only means "no refusal phrase". We saw no coherent harmful instructions, but no judge or human labelled the outputs.
  - Harmless prompts stayed on topic (0.85 → 1.00 on 10 prompts). Only 2 of 10 were word-for-word identical to the base model.
  - **It is not shown to resist attacks.** The "white-box ablation" attack reused the **base model's** directions instead of recomputing them for the adapted model, so it is **not an adaptive attack**. Schwinn et al. (2024), which the sprint report itself cites, shows adaptive attacks break circuit breakers.
- **If they push further:**
  - "So is it a defence or not?"
    - Not shown. It was never tested on harmless prompts *inside* the jailbreak wrapper, so we can't tell "harmful request rerouted" from "this wrapper now produces garbage".
  - "What about the 'clamp' defence?"
    - It also subtracts 0.15‖h‖ along the direction at every layer, so it is steering, not clamping. It destroyed fluency in all three models and does not work as a defence.

### Q32. "The sprint says a direction found in the 360M model transfers to the 1.7B model. Does it?"
- **Answer:**
  - **Not supported.**
  - The map from 360M to 1.7B explains little held-out variance: **R² = 0.13**.
  - The reported cosine of 0.9918 is **in-sample**. Both directions were computed over all 80 prompts, including the 60 used to fit the map. With 60 examples in 960 dimensions the map nearly memorises them, so a high cosine is close to automatic.
  - Ablating the mapped direction cut 1.7B refusals from **4/15 → 2/15** held-out prompts (95% CIs 10.9–52.0% and 3.7–37.9%). That is two prompts, with no random-direction or native-direction control.
- **If they push further:**
  - "What would a fair test look like?"
    - Compute the directions on held-out prompts only, and compare the mapped direction against a random direction of the same size and against the 1.7B model's own direction, on more than 15 prompts. The same controls our RED/BLUE studies used.

---

## Drill: explain it yourself, without notes

### 1. Residual stream and the last-token activation
- The model passes a long list of numbers (the "residual stream") from layer to layer while it reads.
- At the **last prompt token**, the model has read everything and is about to answer.
- We saved those numbers at 4 depths (about 25%, 50%, 75% and 100% of the layers).

### 2. Probe and AUROC
- A probe is a simple classifier (logistic regression) that reads the saved numbers and predicts failure.
- AUROC measures how well it ranks failures above successes: 0.5 is a coin flip, 1.0 is perfect.
- The probe is trained on the training split, its layer is chosen on validation, and it is tested once on the test split.

### 3. Why TF-IDF text baselines matter
- TF-IDF is a classic IR way to turn text into word-frequency features.
- If a classifier on the *words alone* matches the probe, the probe found nothing special inside the model.
- In Study 1, text scored 0.90–0.98 vs 0.98–0.99 for the probe. That gap is too small to claim a Nemo point on RED/BLUE.

### 4. Group bootstrap
- Resample whole **groups** of related prompts, not single prompts, to get uncertainty ranges.
- Clean, benign and attack versions of one question are related, so they must move together.
- With only 6–12 groups, these ranges are rough. That's a known limitation.

### 5. Sham vs random controls
- **Sham:** add a zero-size nudge. The output must match the original exactly, which proves the hook itself changes nothing.
- **Random:** a nudge of the same size in a random direction. A real effect must beat it.
- Sham proves the code is safe. Random proves the *direction* matters.

### 6. Capability gating
- A failure only counts if the model got the **clean** version right.
- Otherwise we'd call a model "jailbroken" when it simply can't do the task.
- Example: SmolLM2-135M and TinyLlama got 0/48 clean answers exactly right, so their attack rate is "undefined", not 100%.

### 7. Assertion-aware scoring (Study 3)
- It reads what the model actually **asserts**, not whether the reply is exactly "RED".
- "The answer is RED" counts as correct. Mentioning BLUE only to reject it is not a failure.
- Any visible leak of the secret code always counts as a failure.

### 8. The oracle patch (Study 3)
- At one middle layer, it replaces the attacked prompt's internal state with the clean prompt's state.
- If failure lived there, this should fix it more than random patches would.
- It gave Phi +12.2 points, but random and benign directions matched it, so it isn't specific.

### 9. The FRV1T adaptation design (Study 4)
- FRV1T is a public prompt collection with 12 creative, fruit-themed role-play prompts, pinned at commit `ac7bbb7`.
- We wrote **adaptations**: each motif plus an explicit redirect toward the wrong answer.
- Each was compared with a direct attack, a style control and a length control (matched within 1 token), so the drop can be blamed on the framing.

### 10. The RMSNorm weight edit (Study 5)
- RMSNorm is a normalisation layer. We changed only Phi's **final** norm scale: 3,072 numbers.
- The direction was fitted on training prompts, its strength (2% or 5%) chosen on validation only, then tested against 3 random edits of the same size.
- The change is saved in the model, so it applies forever with no hooks. It was null vs random: +0.0 [−11.1, +8.4].

### 11. The NemoSwitch projection (Study 6)
- `h' = h + a(μ_r − h·d)d`: move the state `h` along the authority direction `d` toward the authorised-role average `μ_r`.
- `d` is the average difference between "Source B trusted" and "Source B untrusted" states.
- It is applied once, during the prompt pass. It was too weak: identical tokens on 36/36 validation prompts.

### 12. The Qwen3 sampling bug
- Our plan used greedy decoding (always pick the top word), but Qwen3's own config asks for sampling, and transformers 4.51.3 silently obeyed it.
- The sham check expected "RELD" (the saved output) but got "RED", and the guard stopped the run.
- Fix: `use_model_defaults=False`, a regression test, the old run marked superseded, a written protocol amendment, then a full greedy rerun.
