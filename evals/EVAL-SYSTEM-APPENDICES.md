# Kit eval system: appendices

Companion to `EVAL-SYSTEM-DESIGN.md`, split from it on 2026-11-11 at the
owner's word (ADK-135) to keep the design under its 700-line stop-loss.
Section numbers are kept as they were, so references such as "8a.3" still
resolve. Sections 1 to 7 and 9 are in the design.

## 8. Left to the builder

File layout inside the data store, exact JSON field names beyond those
in the design's L0, the correction-signal patterns for the scan (tuned later by owner
marks), how the retro generator splits script and model work, and the order
of D2c to D2f after the first month of data.

## 8a. Calls made after the builder check (designer's calls, owner may override)

A fresh builder read the design on 2026-11-08 and asked questions. Nine
calls below were settled by the designer; two went to the owner (section
8b). Calls 1, 2, 3, 4, 6, 7 and 8 were revised on 2026-11-10 by the review
findings named in them or mapped in section 11.

1. **Job class.** The dispatcher writes `Job: <class>` as a line of the
   Agent call's prompt. Classes are defined in `routing.yaml`; the owner
   approves additions. For the golden store, a script infers the class from
   agent type and the call's description, and the first overreads spot-check
   the inference. The ledger reads the line from the prompt or from the
   brief file the prompt names (B12). `kit-outcome` stays
   `<agent-id> <outcome> [note]`, for reviews and scans only (B14).
2. **Retro mechanism.** The script writes the facts. The main session writes
   the judgement parts itself at checkpoint time: it holds the context, and a
   subagent would cost extra quota for less knowledge. The existing
   checkpoint guard already decides "this session did project work"; the
   retro requirement reuses that test, so there is no new Stop-hook loop.
   Revised (A5): the session rewrites the retro in place at every reply that
   hands the owner a decision, not once (L2).
3. **Shadow-pair sampling.** The sampler is step 3 of the one Agent hook
   (L1, B6). When it selects a dispatch, it denies the first call with fixed
   wording: pair ID, the two models, "dispatch this brief twice, each with
   the line `Pair: <id>`". That is a refusal holding IDs and fixed text,
   which DESIGN.md principle 3 allows. Calls carrying `Pair:` are never
   sampled again, and the decision is sticky per brief hash (A11). A
   selected dispatch whose twin never appears is flagged in the retro as a
   rule break. Reviewers are the only eligible role in the first pass, and
   the live rate is one pair a week (ADK-119).
4. **Pre-dispatch gate behaviour.** Revised (U2): the budget is stated in
   turns, `Turns: N`; the legacy `Tool calls: N` and prose budgets are read
   as in the design's L1. A brief given as a file path is read from the file. No
   parseable budget is a WARN, never a deny (fail open). Only a budget
   in turns above the cap (a tool-call figure only WARNs, ADK-137), a write asked of a read-only agent, or a
   browser-checker brief with no browser check is a FAIL. The escape hatch
   is in 8b.
5. **Golden cases on a machine without the store.** `tests/run-tests.sh`
   reports them as SKIPPED with a count, never as passed (a skipped test is
   not proof). Expected rows for G-05 and G-06 live in an annotation file per
   case, written by the designer and confirmed by the owner in an overread.
6. **Attributing an agent's confession.** Revised (B9): subagents no longer
   call `kit-error`; they confess in the handback's "Errors I made" section,
   and the ledger script attributes each row to the agent ID whose
   transcript holds the handback. `kit-error` is the main session's tool, so
   the session ID is enough. Gate 1 still checks live whether the harness
   exposes a session ID to a shell (ALL-060).
7. **Hook installation.** Revised (B6): the Agent hook and the `ERR` prompt
   hook ship with the kit and are installed by D3b's `hooks/install-hooks.sh`
   into `~/.claude/agent-delegation-kit/`, with state in its `state/` folder,
   and registered by the owner's settings from the printed snippet. The
   installer never edits a settings file. Hooks that are not about the kit
   stay in the working root's `.claude/hooks/`.
8. **Routing table use.** The dispatcher consults `routing.yaml` by
   instruction. The ledger records routed model against actual model (the
   actual one from the transcript, U1), and the retro flags a mismatch. No
   hook pushes routing text.
9. **D2b.** The worktree exists (verified with `git worktree list`). Its
   branch base is the pushed main of 2026-10-01, so gate 2 starts with a
   rebase and a fresh suite run.

## 8b. Owner's questions from the builder check

- ADK-078 (decided 11-08, revised by ADK-119): at most 2 Fable pairs a
  week, reviews only; now Fable runs go to replays and one live blind pair a
  week stays.
- ADK-079 (decided): the dispatcher may add `Override: <check> <reason>` to
  the brief; the gate then allows the dispatch, logs an override row, and
  the retro shows every override for the owner to judge.

## 8c. Open choices (the design proceeds on the recommendation)

| Row | Choice | Recommendation | Where it lands |
|---|---|---|---|
| ADK-121 | How to make pair grading blind | (a) all four: script labels, fixed schema, blind normalizer, owner's guess rate | L4 live pair |
| ADK-122 | Retro current before compaction or a long idle | (a) mini-retro rule plus a PreCompact stamp and a SessionStart-on-compact line, never blocking | L2 |
| ADK-123 | How records move between machines | (a) private git repository not on GitHub, one folder per machine, SSH pull, USB bundle meanwhile | L0 |
| ADK-124 | Which text may leave a machine | (a) one line of text per row at most; retro prose stays local; leak scan on every pack | L0 |
| ADK-125 | Mac transcript retention | (a) set it to 365 days at the next Mac session | Section 3 |
| ADK-127 | Routing work to Fable 5.2 | (a) owner starts a main session with the full model ID; first new-model comparison re-runs the L4 re-think | L4 |
| ADK-128 | The owner's name in old public log entries; a hygiene test that scans untracked files | (a) a short kit session rewords them and fixes the registry test path | Repository hygiene, outside this design |
| ALL-126 | Machine identity | (a) name the install in `~/.claude/machine-name`; rename the hostname at the next planned reboot | L0 |

## 10. Data in hand that nothing uses

Revised 2026-11-10. Each line: the signal, where it is, what it could
decide, and whether this design now uses it.

- **The model that ran**, on the assistant records of all 92 subagent
  transcripts (verified 2026-11-10). Decides routed-vs-actual mismatches and
  per-model metrics from the existing store. Now used: L0 ledger.
- **Token usage fields** in every transcript, never summed per dispatch.
  Decides cost per job class and cost to first decision immediately. Now
  used: L0 cost.
- **Contradictions sections** in about 59 of 83 handbacks (scanner figure),
  never tallied. A per-brief count measures brief quality. Now used: gate 1
  tally.
- **Agent calls that produced no agent ID**: 107 Agent calls against 92
  subagent transcripts (verified 2026-11-10). Could show denied or failed
  dispatches that cost the owner a retry. Now used: the ledger records them;
  the cause is unverified.
- **Subagent metadata files** beside each subagent transcript: agent type,
  worktree, description, spawn depth and background flag (verified on
  1322ef6e, agent type on all 92 on 2026-11-10). Gives the ledger agent type
  and worktree for free. Now used: L0.
- **Background test results that landed after a reviewer's report**
  (33a688bc, c2477b50) and corrected it: a signal that reviewers report
  before their evidence is complete. Not yet used; a candidate check for the
  reviewer handback ("report only after background results land").
- **Git history after each reviewed commit**: which findings were later
  fixed or re-found. Decides whether a finding was real without owner time.
  Now used: L4 replay grading.
- **The owner's guess of the model on each pair**: not collected before
  P-001. Measures how blind grading really is. Used once ADK-121 is answered.
- **Not used, deliberately**: raw transcript text on other machines. It
  stays there; only derived rows travel (ADK-123, ADK-124).

## 11. Finding coverage

Every finding of the first blind review pair (P-001, owner-graded real) and
where this revision resolves it. Fix items are those of the merged fix list.

| Finding | Fix item | Resolved in |
|---|---|---|
| U1 model recorded on all transcripts | 1 | Section 3; L0 dispatch ledger; 8a.8; section 10 |
| U2 budget unit is turns; prose budgets; cost | 10 | L0 cost; L1 budget bullet; 8a.4 |
| U3 overread will not fit; caps; pairs apart | 3, 18 | Section 2 goal 4 and anti-goal; L2 overread budget; section 6 |
| U4 promotion needs 12 to 16 weeks | 19 | L4 "Why this layer changed", replays, routing change rule |
| U5 supervision metric rewards silence | 23 | L4 metric 4 (ADK-118 weights) |
| U6 blind grading is not blind | 24 | L4 blinding paragraph, OPEN ADK-121; section 8c |
| U7 spot-check population undefined | 17 | L2 item 5 |
| U8 harness assumptions untested | 14 | L1 probes; section 7 gate 1 |
| U9 task bank costliest, least certain | 22 | L4 planted-defect bank deferred |
| A4 scored party picks its evidence | 17 | L2 item 4; L0 severity floor |
| A5 retro goes stale (owner severity 1) | 16 | L2 opening; 8a.2; OPEN ADK-122 |
| A8 G-01 reads the live cap; G-04 needs an annotation | 15 | L3 two rules |
| A9 counts; non-kit dispatches | 4 | Section 3 first bullet; L0 wrong-agent-type event |
| A11 sampler sticky per brief hash; snapshots | 13 | L1 brief snapshot; L4 live pair; 8a.3 |
| B6 not reconciled with D3 | 12 | L1 placement; 8a.3 and 8a.7 |
| B7 no writer for the findings ledger | 6 | L0 findings ledger |
| B9 subagent `kit-error` conflicts with read-only roles | 9 | L0 error log; error calling section; 8a.6 |
| B12 `Job:` line was in the brief file | 8 | L0 dispatch ledger; 8a.1 |
| B14 derive "merged" from git | 7 | L0 outcome rows; 8a.1 |
| B-c1 "five" calls listed as nine; two Contradictions figures | 2 | 8a intro; section 3 |

Fix items without a finding of their own: 5 (the `evals/DESIGN.md` path,
section 1), 11 (machine fields, L0, OPEN ADK-123 and ADK-124), 20 (the live
weekly pair, L4), 21 (hindsight contamination, L4 and section 9), 25 (Fable
5.2, L4, OPEN ADK-127).
