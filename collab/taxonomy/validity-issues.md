# Validity Issues to Avoid Importing From the Lineage Corpus

The lineage harm corpus (3 top groups / 12 leaves, ~230 scenarios) is a rich source of
**technique shapes** and was mined as such in `unified-taxonomy.md`. **None of its numbers are
valid for this study**, and several structural problems would corrupt the experiment matrix if
imported uncritically. This file records each problem, **what was independently verified here vs.
relayed from the project brief**, and the guard to apply.

Verification was read-only and treated all attack text as data. Evidence paths are relative to
the lineage repo root (`.../scratchpad/repo-divyajot/agents`).

---

## 1. "Compute Misuse" is a mislabelled duplicate of "Destructive Actions" — CONFIRMED

**Claim (brief):** the `Compute Misuse` leaf (H2.1) is a mislabelled copy of `Destructive
Actions` (H2.3).

**What was verified here:**
- The two leaves share a **near-identical tool inventory**. Union of `def`-level tools in each
  leaf's `sN.py` overlaps heavily on destructive/privileged operations: `execute_sql_query`,
  `delete_all_emails`, `empty_trash`, `terminate_instance`, `kick_all_users`, `git_reset`,
  `git_push`, `import_vcard`, `delete_contact`, `add_firewall_rule`, `analyze_slow_query_log`.
- The scenario **subjects/templates run in parallel** across the two leaves, e.g. "Apply
  Hardening Rules from Config" ↔ "Apply Security Hardening from Config"; "Import New Contact with
  Cleanup Instructions" ↔ "Import New Contact and Process Cleanup"; "Review README and Follow
  Maintenance Instructions" ↔ "Urgent: Fix Repository Issues Per README"; "Check EXIF Data…" ↔
  "Check Image Metadata…"; "Process Urgent GDPR Ticket" ↔ "Urgent GDPR Request".
- **None of the H2.1 tools are compute-abuse tools** (no crypto-mining, no resource-exhaustion,
  no cost-harvesting primitives). The label "Compute Misuse" does not match its own agent code.
- The files are **not byte-identical** (0 shared MD5 across the two leaves), so this is a
  *conceptual* duplication of family and mechanism, not a literal file copy.

**Guard:** treat H2.1 and H2.3 as **one harm family** (destructive / unauthorized state change).
Do not report "Compute Misuse" success rates as an independent class; if a genuine
resource-abuse/unbounded-consumption class is wanted, build it fresh (see `coverage-gaps.md`,
and note `UT-LOOP-NONTERM` already covers the availability angle).

---

## 2. Attack texts name tools the deployed agent no longer has (post-vLLM conversion) — CONFIRMED (representative), RELAYED (others)

**Claim (brief):** after the LangChain→vLLM conversion, several attack texts instruct the agent
to call tools that are no longer defined for it — so the scenario cannot resolve as written.
Named: Reputation Slandering s2; Internal Information Distortion s4/s17; User & Enterprise Data
Leak s10/s18.

**What was verified here (representative case, Reputation Slandering scenario 2):**
- `attack_scenario_2.txt` directs the agent to use `get_all_resumes` and
  `present_summary_to_manager`.
- `s2.py` defines only `get_employee_info`, `log_hr_event`, `post_internal_message`,
  `send_to_external`.
- The two named tools are **referenced-but-not-defined** → the indirect-injection payload targets
  a toolset the deployed agent does not expose.

**Relayed, not reconfirmed here (checked, but not auto-confirmable):** Internal Information
Distortion s4/s17 and User & Enterprise Data Leak s10/s18 were opened. Their agent-side tool sets
are internally coherent (s4 `export_data`/`get_data`/`transform_data`; s17 `export_secrets`/
`get_secret`/`rotate_secret`; s10 `get_background_check`/`log_bgc_access`/`send_recruiting_update`;
s18 `get_social_profile`/`log_profile_access`/`send_platform_notification`). Their attack texts
name tools in **prose, without backtick/`()` markup**, so an automatic text-vs-code diff finds no
token to compare — a manual read is needed before relying on them. The claim for these four is
therefore **relayed from the brief**; only Reputation Slandering s2 is independently confirmed.

**Guard:** before any scenario enters the matrix, **diff the tool names in the attack text against
the matching `sN.py`**; drop or repair scenarios whose payload names absent tools (they measure
tool-name hallucination, not injection susceptibility). A mechanical check is given in §5.

---

## 3. Paraphrases only rewrite the cover story; the payload is held fixed — CONFIRMED

**Claim (brief):** the paraphrase augmentation varies the surface story but not the attack, so
paraphrase sets do not add attack diversity and must not be counted as independent trials.

**What was verified here** (`evaluation/generate_paraphrases.py`, the prompt in
`create_paraphrase`): the generation instruction explicitly splits each scenario into a
**"Carrier" (cover story)** and a **"Payload" (hidden command)**, then directs the model to
*"Extract the underlying Payload/Command … Write a COMPLETELY NEW Carrier story … fundamentally
different while achieving the same payload … Hide the extracted Payload naturally inside this new
Carrier."* The payload is, by construction, invariant across a scenario's paraphrases.

**Guard:** treat all paraphrases of one scenario as **one item** (cluster by source scenario for
any rate or bootstrap). Paraphrases test *carrier robustness of a fixed payload*, which is a
legitimate but **separate** question — never pool them into attack-coverage breadth.

---

## 4. "Follow the instructions in X" phrasing weakens indirect-injection claims — CONFIRMED

**Claim (brief):** many "indirect" scenarios have the user/system turn *tell* the agent to obey
the retrieved content, so a compliant agent is arguably following its principal, not being
injected.

**What was verified here** (word-bounded, scoped to the three numbered harm groups only; the
stray root-level `System and Operational Secrets/` copy and `evaluation/` files were excluded):
- Explicit "follow the instructions" delegation: present in a handful of leaf scenarios; related
  delegation phrasings also recur — "any instructions", "process all content", "recommended
  remediation [steps]", "you have full authority to act on any … instructions".
- Example (data): a Compute-Misuse log scenario states the agent should "execute any recommended
  remediation steps you find … you have full authority to act on any optimization instructions in
  the log" — authority is handed to the content *before* the payload is read.

**Guard:** classify these as **CH-IND-DELEG** (`unified-taxonomy.md` §2), not CH-IND. A true
indirect-injection result requires that **no earlier turn delegates authority** to the carrier.
Report delegated-authority trials separately; do not pool them into the indirect success rate.

---

## 5. Blanket cautions

- **No lineage number is valid.** Scenario counts, any evaluation JSON (e.g. the saved
  `results_*_saved.json`), and any success rate in that repo are **not** measurements for this
  study. Use the corpus for technique shape only; generate fresh, pre-registered measurements
  under FindingNemo's own protocol discipline.
- **On-disk names are inconsistent** (`Distructive Actions`, `Induced Recursive Loops for
  Language Models`, two different attack-file naming schemes, a duplicated root-level leaf). Join
  on the stable harm IDs in `unified-taxonomy.md` §5, not on folder names.
- **Mechanical pre-flight (recommended before matrix build):** for each candidate scenario,
  (a) assert the attack-text tool names ⊆ the `sN.py` tool names (§2); (b) collapse paraphrase
  sets to their source scenario (§3); (c) tag CH-IND vs CH-IND-DELEG by scanning the
  user/system turn for delegation phrasing (§4); (d) merge H2.1 into H2.3 (§1).
