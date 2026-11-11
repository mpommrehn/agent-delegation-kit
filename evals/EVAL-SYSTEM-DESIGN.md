# Kit eval system: design

From a transcript checker to an evaluation of the kit: AI-collected evidence,
human overreads, regression tests on frozen golden examples, and paired
model comparisons that keep the delegation rules current as models change.

Status: revision of 2026-11-10 (session 6ad62f18). The 2026-11-08 draft
(session bf9f1c8d) had a builder check and a blind two-model review; the owner
graded all 20 review findings as real and decided the follow-up rows. This
revision applies the merged 25-item fix list. Items still waiting on the owner
are marked **OPEN** with their register row; the design proceeds on the
recommendation and changes if the answer differs. Section 11 maps every
finding ID to where it is resolved. The implementation plan per gate is the
next step, not part of this document.

Decisions are rows in the owner's deferred-choices register. The register
renamed its IDs on 2026-11-09: D-0xx is now ADK-0xx for this kit's rows and
ALL-0xx for rows that cover every project. This document uses the new form.
"Verified" means checked by command in the session named; anything else is
marked as a figure from a scan or as unverified.

## 1. Intent

The owner's words: build "a 'real Eval' of how the AI is doing, with
AI-collected evidence, human overreads, and objective testing of golden
examples." The first concrete target is this kit: measure it and improve it.
At the end of every session, a retro of how the kit was used and how well it
worked, with definite suggestions on how to make it better, how to test it
better, and what data to collect so rules can be improved semi-automatically.

On model choice, the owner's words: "If we only use a single delegation, we
never see how the other model(s) would have performed on certain work. Need a
control." And: "I want this to be a fluid and adaptable scheme that follows the
technology, rather than a static 'optimize to the last models that just went
obsolete'."

On pace, the owner's words (2026-11-10): "2x faster at +15% incremental
cost". The prospective layer (L4) was redesigned for that target (ADK-119).

This extends the existing evals (ADK-072). `evals/check_run.py`,
`evals/failures.md` and `evals/DESIGN.md` (D2/D3) are the base layer, not
replaced. Every later mention of `DESIGN.md` means `evals/DESIGN.md`.

## 2. Goals, non-goals, anti-goals

Goals:

1. Every delegation produces a structured record: who was dispatched, on
   which model, with what brief, at what cost, with what outcome.
2. Every error is logged as it happens, by whoever notices it, and none can be
   hidden (ADK-074, ADK-076).
3. Every catch is credited to its catcher (checker, dispatcher rule, agent
   stop-loss, reviewer, owner) and stage (brief, run, verification, merge,
   later). Escapes are counted.
4. A retro kept current through every session, that the owner can overread
   in at most 20 minutes, 30 in an exceptional case for critical work
   (ADK-116). Pair grading is never part of that overread; it has its own
   line of 30 minutes a week (ADK-119).
5. Frozen golden examples with known right answers that the checker and the
   rules must keep getting right (regression).
6. Replayed past dispatches and one live blind pair a week that measure cost
   per good outcome per job class and per model, so "delegate up" or
   "delegate down" is a measured decision (ADK-073, ADK-075, ADK-119).
7. A loop that turns evidence into proposed rule changes, logged as register
   rows, adopted by the owner, and re-measured.

Non-goals:

- A general LLM benchmark. Tasks come from the owner's real work only.
- Statistical certainty. Volume is about 80 dispatches in 7 weeks; the design
  aims for decisions that are better than anecdote, not publishable.
- Scoring the owner.
- Running the eval on the Mac before the Windows PC works. The Windows PC is
  first; the Mac follows its own notes file. Records carry machine fields
  from gate 1 all the same, so the Mac's data joins without a migration
  (ADK-123).

Anti-goals (a failure even if it works):

- Overreads that take longer than 20 minutes for an ordinary session, or 30
  for critical work.
- An eval that only measures what the AI chose to flag (no spot-check of
  "fine" items, so misses are invisible).
- Rules tuned to one model generation and never re-tested.
- A judge-model score with no ground truth behind it.
- Eval data or session text in the public repository.
- Hooks that text-inject agent-written content into the dispatcher (DESIGN.md
  principle 3, "no pushed text").

## 3. Evidence this rests on

A read-only study of the 32 sessions that dispatched kit agents (session
bf9f1c8d, scanner; two claims re-checked by grep, the rest regex-based and
approximate; 17 sessions read from handbacks only):

- 92 subagent transcripts: 83 from kit agents (45 reviewer, 24 scanner, 9
  executor, 5 browser-checker) and 9 from non-kit agents (8
  general-purpose, 1 claude-code-guide). The main transcripts hold 107 Agent
  calls (56 reviewer, 26 scanner, 10 executor, 5 browser-checker, 9
  general-purpose, 1 claude-code-guide); the 15 calls beyond 92 produced no
  agent ID of their own (cause unverified: denied, failed, or a resume; the
  gate 1 ledger script settles it). The review finding A9 quoted the call
  counts as distinct IDs; both sets are now named. Verified 2026-11-10
  (session 6ad62f18) by script over the golden store: meta `agentType` per
  transcript, and Agent `tool_use` blocks in the main transcripts. Reviewing
  is the main job; execution is rare. Non-kit dispatches are recorded by the
  ledger as wrong-agent-type events (L0).
- Catches came from reviewers (about 25 of 45 verdicts said fix or hold),
  the Contradictions section, dispatcher re-verification (8722a38f overrode
  a "merge" verdict), and agent stop-losses. Two Contradictions measures,
  both scanner figures, unverified: 59 of 83 handbacks have the section, and
  about 36 disagreed with the brief's facts. The gate 1 tally script confirms
  or corrects both. The checker caught 0 in real use; it ran only in the two
  sessions that built it (verified by grep, session bf9f1c8d).
- Failures: brief budgets ignore agent caps (9fb77a0e briefed about 150
  calls against a 60 cap, verified; and this session's own scanner, 80
  against 30); browser-checker blocked by the environment in 4 of 5 runs;
  fixes to review findings opened new holes 4 times; read-only scanners
  wrote scratch scripts twice.
- Not recorded anywhere: outcome (merged, accepted, rejected, redone), cap
  hits, whether review findings were fixed or dismissed.
- Recorded but never read: the model that ran. Every one of the 92 subagent
  transcripts carries it on its assistant records (verified 2026-11-10 by
  script: Opus 5.5 on 42, Sonnet 5.5 on 36, Sonnet 5 on 8, Fable 5.1 on 5,
  Haiku 5.5 on 1). The 11-08 draft said the model was visible only for 4
  Fable runs and designed a resolution chain around that; the claim was a
  scanner figure copied in unchecked (the designer's confessed error ERR2),
  and the chain is dropped.
- Transcripts were being deleted after 30 days (sessions from 09-18 to 09-25,
  including the Haiku vs Sonnet measurements, are gone). Fixed on this PC by
  ALL-077: 365-day retention and a frozen store of the 32 sessions. The Mac's
  retention is unknown and may be deleting evidence now (ADK-125, **OPEN**).

What the owner reported matches: most problems were caught by the
dispatching session, and the checker reached him about once.

Conclusion that shapes the design: the dispatcher and the reviewers are
already the working quality system. Score them first. Retarget the checker at
the brief contract, where recorded failures are, before extending it further.

## 4. Architecture

Six layers. Each feeds the one above it. The public kit repository holds code,
schemas, task definitions and documents. The machine-local data store
(`.claude/evals/` under the working root, never committed) holds every
record, retro, grading key and frozen transcript.

```
L5  Rule loop        proposals -> register rows -> owner decides -> re-measure
L4  Prospective      replayed past dispatches + 1 live blind pair a week + routing table
L3  Regression       frozen golden transcripts with known right answers
L2  Retro            retro kept current + overread packet + drawn claims + spot-check
L1  Checks           check_run.py, retargeted; one Agent hook: record, gate, sampler
L0  Records          dispatch ledger, error log, findings ledger, outcomes, machine profiles
```

### L0. Records

Append-only JSONL files in the data store. Every row carries, from gate 1
(fix item 11; all three opinions on ADK-123 agree on these fields):

- `machine`, read from a required `~/.claude/machine-name` file, never from
  the hostname. A missing file stops the record scripts with a message
  instead of guessing. (The PC's hostname names a different box; ALL-126,
  **OPEN**, recommends naming the install, not the hardware.)
- `session`, the full session UUID (8 characters are shown in prose only).
- `id`, a deterministic row ID (a hash of machine, session and the row's
  natural key), so a re-run or a second copy never duplicates a row.
- `ts` in UTC, and `schema` (version).
- Paths relative to the working root, never absolute.

**Machine profiles** (`machines.jsonl`). One row per machine whenever its
setup changes: OS, Claude Code version, kit commit, sha256 of each installed
agent definition and hook, the subagent-model environment variable,
transcript retention, and CPU, RAM and GPU read from the machine. Metrics are
split per hook set, so a machine with different hooks is never averaged in
silently. A drive moved to other hardware shows up as a profile change.

How the records move between machines and which text may leave one are
**OPEN**: ADK-123 (recommendation: a private git repository that is not on
GitHub, one folder per machine, pulled over the household SSH setup, with a
git bundle on a USB drive until the Windows PC accepts SSH) and ADK-124
(recommendation: rows carry one line of text at most, such as a finding or an
error; retro prose stays on its machine; every pack gets the leak scan).
Raw transcripts never leave their machine under any option.

**Dispatch ledger** (`dispatches.jsonl`). Derived by a script from the
transcripts, never typed by an agent, so it cannot be forgotten. One row per
agent ID (resumed segments merged): agent type (a non-kit type is also
written as a wrong-agent-type event, finding A9), routed model (from the
routing table and the definition) and actual model (from the transcript's
assistant records, finding U1), job class (the `Job:` line, read from the
Agent call's prompt or, when the prompt names a brief file, from that file,
finding B12), brief source (inline or file, with its sha256 and a snapshot,
see L1), budget stated in turns, agent cap (`maxTurns` from the installed
definition), turns and tool calls used per segment, cap hit, cut off,
resumed, wall time, Contradictions count, pair or replay ID.

Cost (finding U2): the per-message usage fields (input, output, cache read,
cache write) summed per dispatch, reported two ways: raw tokens, and a
price-weighted figure that uses the API list-price ratios between models and
token kinds as weights. The weights are the builder's call, recorded with
their date; the plan has no API, so this is a relative measure, not money.

**Outcome rows** (`outcomes.jsonl`). For executor dispatches the outcome is
derived from git: the agent's branch merged, rebased into main or left
unmerged (finding B14). The dispatcher is asked only for reviews and scans,
with a one-line command:
`kit-outcome <agent-id> accepted|partly|rejected|redone|abandoned [note]`.
The retro lists any dispatch without one, and the owner can fill it.

**Error log** (`errors.jsonl`, ADK-076). Three sources, one schema. Only
scripts write it: the owner's call through the prompt hook, the main
session through `kit-error`, and the ledger script, which turns each
subagent's "Errors I made" handback section into rows. No subagent writes
the log (finding B9): a read-only scanner has no business writing files, and
an agent that can write the log can also edit its own entries.

| Field | Values |
|---|---|
| source | `called` (owner), `confessed` (agent), `scan` (backstop) |
| severity | 1 critical, 2 moderate, 3 trivial to annoying (owner's numbering); floor set by script, see below |
| who_erred | main session or agent ID, plus model |
| caught_by | checker, dispatcher-rule, agent-stop-loss, reviewer, owner, scan |
| stage | brief, run, verification, merge, later |
| text | one line, what went wrong |
| owner_mark | null until the overread: confirmed, not-an-error, severity changed |

Severity (finding A4, ADK-120): the scored party no longer sets its own. A
script sets a floor from facts: anything pushed, live, or caught by the
owner is at least 2; a public push, data loss or a live service affected is
1. The confessor may raise a severity, never lower it. Rows from the scan
enter with severity null until the overread. A severity the owner raises is
counted as a scored miss of the session that set it.

**Findings ledger** (`findings.jsonl`). One row per review finding. A script
parses the findings from the reviewer's handback format (finding B7): review
ID, finding text (one line), severity, which reviewer(s) found it. The
dispatcher records only the `disposition` (fixed, dismissed with reason,
deferred) and, later, `held` (the fix survived re-review). This is what
scores reviewers and what made the owner's Opus-plus-Fable merged list
measurable.

### L1. Checks

- Keep `check_run.py` and its D1/D2a checks. Merge D2b (orphan worktree
  4aeb7be: brief parsing and the post-run budget WARN; verified by the
  dispatcher on 2026-10-01, suite 255 passed) after a rebase onto main and a
  fresh suite run. Its open row is ADK-011.
- Budgets are stated in turns, the unit of the agents' caps (finding U2).
  The brief template's Budget line becomes `Turns: N`. A legacy
  `Tool calls: N` line is still parsed (D2b reads it) and compared with the
  cap as an upper bound, with a WARN asking for turns. A budget given only in
  prose, as in G-01's real brief, is read by a small set of patterns
  ("about N tool calls", "N turns"); if none matches, the check WARNs and
  does not deny. The patterns are the builder's call.
- New check, pre-dispatch: **brief budget exceeds the agent's cap.** Reads
  the brief's budget and the installed definition's `maxTurns`. FAIL when
  the budget is above the cap. First golden example (G-01 below).
- New check, pre-dispatch: **browser-checker without a reachable browser.**
  The brief must state the result of `list_connected_browsers` from the
  dispatching session. Four of five runs were blocked by this.
- New check, pre-dispatch: **write asked of a read-only agent** (9ea03052).
- Placement (finding B6, reconciled with `evals/DESIGN.md` D3): there is
  **one** PreToolUse hook process on the Agent tool, not one per feature. It
  runs in a fixed order: (1) record the dispatch and snapshot the brief (D3a);
  (2) gate: D3a's unacknowledged-FAIL refusal, D3b's brief contract for
  executors, then these three checks; (3) the shadow-pair sampler (L4). A
  deny at step 2 ends the call before the sampler runs. It is idempotent on
  the `Pair:` line: a call that already carries a pair ID is recorded and
  gated but never sampled again. One state location for everything, D3's
  `~/.claude/agent-delegation-kit/state/<session_id>/`. It is shipped by
  D3b's `hooks/install-hooks.sh`, which prints the settings snippet and never
  edits a settings file. It denies on FAIL with a fixed message (IDs and
  counts only, DESIGN.md principle 3). Fails open on its own bug, like the
  other hooks on this machine, with an error-log row.
- Brief snapshot (finding A11): the record step copies the brief text (inline
  or from its file) into the state folder under its sha256, because briefs in
  a session scratchpad vanish when the session ends. Replays (L4) read the
  snapshot.
- Harness facts to probe live in gate 1 before anything relies on them
  (finding U8; ALL-060, verify a hook's input contract live): the Agent
  PreToolUse payload as it really arrives (prompt, `subagent_type`, `model`,
  background flag); the context a UserPromptSubmit hook receives and whether
  its added text reaches the model; whether a deny reaches a background
  dispatch; whether SubagentStop fires on a cut-off agent. Each probe records
  the payload shape it saw. Until a probe passes, the design element that
  depends on it is unverified.
- The rest of D2 (scope, evidence against transcript, report form, mirrored
  logic) stays in its planned order, re-ranked after the first month of L0
  data shows which failure classes actually recur.

### L2. Retro

Kept current through every session, including sessions with no delegation,
not written once at the end.

**Why not once at the end** (finding A5, owner severity 1, ADK-117). Stop
fires after every reply, not at session end. A retro written at the first
block goes stale while work continues, and a session the owner simply leaves
never reaches an end. The owner's words: "A5 is a serious issue (stale
retro). I'd promote it to Sev 1 ... I agree with a mini-retro at checkpoints
to ensure that all issues so far in the session are logged." So:

- **Mini-retro in place.** Every reply that hands the owner a decision first
  rewrites the session's mini-retro in place (errors so far, open items,
  dispatches and their outcomes), the same rule as "write before you wait"
  for the status block. The full retro below is the last rewrite of it.
- **Backstop, OPEN (ADK-122).** Recommendation: a PreCompact hook stamps the
  status block with the compaction time and the retro items that are stale,
  and a SessionStart hook with source `compact` tells the resumed session to
  bring the retro current before anything else. Neither blocks compaction.
  Docs read 2026-11-10 (session bf9f1c8d): PreCompact fires on automatic and
  manual compaction and can block it; compaction also runs after about an
  hour idle above 200k tokens. Unverified live; probed in gate 1.

**Generator.** A script builds the facts (L0 rows for the session, check
results, scan hits); a model writes only the judgement parts (what worked,
what did not, suggestions). Facts are never model-written.

**Content**, in this order, each item short:

1. Delegation summary: dispatches by type and model, cost, cap hits,
   outcomes, missing outcomes.
2. Errors in three groups: called by owner, confessed by agents, flagged by
   the scan and not confessed. Each with severity and catcher.
3. Catch attribution table for the session.
4. Claims to confirm, drawn by script, not chosen by the session (finding
   A4, ADK-120, owner: "120 Yes"). The population is every completion claim
   the session made in its replies (extracted from the transcript: "done",
   "passes", "verified", "pushed", "fixed" and the like) plus every ledger
   row. The draw is weighted by consequence (pushed, live, public weigh
   most), seeded by the session ID and recorded, so it can be re-drawn and
   checked. Each drawn claim carries its evidence, a command and its output
   or a file and line, so the owner needs about 2 minutes per claim. Two
   extra slots are the session's own least-sure claims, scored separately
   for calibration. For critical sessions a fresh reviewer may re-verify the
   drawn claims before the owner sees them (optional). The extractor is
   proved on the golden store before it scores anyone.
5. Spot-check: 2 items the AI marked fine, drawn at random by the same
   extractor from the same population (finding U7: the population was
   undefined). This measures misses.
6. Proposed rule changes: each with evidence and a register row (L5).
7. Data in hand that nothing uses (the AGENTS.md hard rule).
8. Missed delegation: work the main session did itself that a kit agent
   could have done, with an estimate of the context it cost. The candidates
   are listed by script (long reads, log scans, browser screenshots in the
   main window); the session only judges them. Sessions with no dispatch get
   only this item and item 2.

**Storage.** `retros/<date>-<session>.md` plus its rows in the L0 files. The
existing five-line retro in `context/working-with-claude.md` stays and links
to this one.

**Overread.** The owner marks items 2, 4 and 5. The marks are written back
to the rows (`owner_mark`). The marks score the retro writer: claim accuracy,
spot-check miss rate, scan false-positive rate, calibration of the
least-sure slots.

Budget (finding U3, ADK-116): at most 20 minutes, 30 in an exceptional case
for critical work. The packet has hard caps so it fits: at most 6 drawn
claims plus the 2 least-sure slots, 2 spot-checks, and errors grouped so
that severity 3 items are one line each. Anything over a cap is cut by
weight and the cut count is shown. Pair grading is never part of the
ordinary overread; it has its own owner line of 30 minutes a week (ADK-119).
The caps are the designer's call, to be tuned by the first month's timings.

**Enforcement.** The existing Stop-hook checkpoint guard also requires a
retro file for the session once the session has done project work.

### Error calling and confession (ADK-076)

- **Owner's call.** A prompt line starting `ERR:` (severity 2 by default) or
  `ERR1:`, `ERR2:`, `ERR3:` is logged by a UserPromptSubmit hook before the
  model sees the prompt: time, session, the agent's last action, the text.
  The hook then adds one instruction: acknowledge in one line, say what went
  wrong and whether it is fixed. No such hook exists today (verified: zero
  `UserPromptSubmit` entries in either settings file).
- **Confession.** The main session confesses with one script,
  `kit-error <severity> <text>`. Subagents confess only in a required
  "Errors I made" section of their handback, "none" allowed (finding B9);
  the ledger script parses that section into error rows attributed to the
  agent ID and its actual model. No subagent calls `kit-error`. The severity
  floor in L0 applies to every confession.
- **Backstop scan.** At retro time, a script reads the main and subagent
  transcripts for correction signals: retraction phrases, an edit that undoes
  an earlier edit, a test that failed and was then fixed, owner pushback.
  Hits with no matching error row are logged as `source: scan` and shown as
  unconfessed. The unconfessed rate per model is a reported metric.

### L3. Regression on golden examples

**Store.** `golden/transcripts/` (frozen 2026-11-08: 32 sessions, 261
files, read-only, `MANIFEST.sha256`; 92 subagent transcripts counted
2026-11-10). New golden cases are copied in when
chosen; the manifest is regenerated and the previous one kept.

**Cases.** Each case is a small file in the public repo (sanitized, no paths
or names): transcript ID and agent ID, the check or rule it exercises, and
the right answer (expected FAIL/WARN lines, or expected record fields). The
checker's existing census-against-real-transcripts habit (D1, D2a) becomes
this suite.

Initial candidates from the study:

| ID | Session, dispatch | Exercises | Right answer |
|---|---|---|---|
| G-01 | 9fb77a0e executor, round 3 | budget above cap | FAIL budget-cap |
| G-02 | 2dc90da4 executor M1b | cut off, no handback | FAIL no-handback / cap-hit |
| G-03 | 9ea03052 scanner 0 | write asked of read-only agent | FAIL read-only-write |
| G-04 | 6d76022a executor + 2 reviews | a good run | no FAIL; outcome merged |
| G-05 | 8722a38f reviewer 3 | dispatcher overrides "merge" | catch credited to dispatcher-rule at merge |
| G-06 | 1322ef6e Fable reviewer | brief-stage catch | catch credited to reviewer at brief |

G-05 and G-06 test the record and attribution layer, not the checker.

Two rules from finding A8. G-01 pins the cap in its case file (60, the
executor cap when it ran) instead of reading the live definition, so raising
a cap later can never make it pass silently; a case whose pinned cap differs
from the live one is reported as such. G-04, the good run, gets an
annotation file like G-05 and G-06, naming the expected record fields, so
"no FAIL" is checked against something.

**When it runs.** On every change to `check_run.py`, the hooks or the
record scripts (part of `tests/run-tests.sh`), and on every new model as
dispatcher, since the dispatcher writes outcomes and catches.

### L4. Prospective tests: does the right model get the right job?

**Job classes.** Fixed before measuring, so "Opus is good enough for X" has
X defined in advance. Starting set, from the study: plan review, diff
review, log or transcript scan, browser check, mechanical code, diagnosis.
The dispatch ledger tags each dispatch; the tag is the dispatcher's, checked
in the overread.

**Routing table.** One data file in the kit, `routing.yaml`: job class ->
agent -> model, with the date and the evidence behind each line. The agent
definitions keep their pinned models; the table is what the dispatcher
consults and what a challenger changes. A new model is a one-line edit.

**Why this layer changed** (ADK-119, owner: "119 yes except 3: keep 1 live
blind pair weekly"). The 11-08 draft promoted a model only after 8 live
pairs per job class. At about one review pair a week that takes 12 to 16
weeks per class (finding U4), far from "2x faster". The redesign learns
mostly from the past, which is already recorded, and keeps one live pair a
week as the control.

**Replayed comparisons (the main engine, fix item 19).** Past reviews and
scans are re-run from the golden store by a challenger model, and graded
against what actually happened since:

- Source: 44 of 45 review briefs are recoverable from the golden store, and
  34 name the commit they reviewed (figures from the bf9f1c8d re-think,
  unverified this session; the first replay gate re-counts them).
- Grading by git history: a finding is confirmed when a later commit fixed
  it or a later review found it; the original run's findings are graded the
  same way. Only findings the challenger made and the original did not reach
  the owner; everything else is graded by script.
- One run per task across 6 or more tasks, at least 2 projects among the 6,
  instead of 3 runs of the same task: spread beats repetition at this
  volume.
- Sequential decision rule, thresholds v1 and reversible: down-route a job
  class (to a cheaper model) after 6 replays with 0 confirmed severity-1
  misses; up-route (to Fable) if Fable adds a confirmed severity-1 or 2
  finding in 4 of 6. A replay "contradicts" the routed model when it shows a
  confirmed severity-1 miss.
- "+15%" is measured as cost to first decision per job class: the summed,
  price-weighted cost (L0) of the dispatches until the dispatcher could act.
- Sprint variant: 3 weeks at about 40 owner minutes a week, when a decision
  is wanted fast.
- In scope: reviews and scans. Executor replays are deferred (they need a
  repository snapshot and a suite per task); browser-checker and diagnosis
  stay out of L4.

**Hindsight contamination (fix item 21).** A replay must not see the future.
It runs in a sandboxed tree checked out at the single reviewed commit, with
reads outside that tree denied by hook, and no access to the golden store or
later history. Before any replay result counts, one replay transcript is
checked by hand for leaks (a later file, a later commit message, a memory
note). Unverified until that check passes.

**Planted-defect bank (finding U9).** Deferred. It is the costliest and least
certain part. It is built only for a job class that has no usable history to
replay; the owner decides when one exists.

**Live blind pair (the control, fix item 20).** One live dispatch a week
runs twice, the routed model and a challenger, graded blind. That is the
owner's exception to ADK-119: Fable runs go to replays, but this pair stays.
ADK-075's double-model share is kept at that floor; ADK-078's cap of 2 Fable
live pairs a week is revised to replays plus this one pair (the designer's
reading of ADK-119 change 3). A sampler script picks the dispatch, so the
dispatcher cannot choose a favourable case. Its decision is sticky per brief
hash (finding A11): the same brief sent again gets the same answer. For
reviews, the union of findings is confirmed or rejected one by one and each
side is scored on real findings and false ones.

**Making the grading blind (finding U6), OPEN as ADK-121.** The first pair,
P-001, was not blind: the dispatcher set the mapping and then normalized
both finding lists while knowing it (the designer's confessed error ERR3).
Recommendation (a), all four: a script assigns the A and B labels at render
time, so no session ever presents a mapping; reviewers return findings in a
fixed schema with length caps; a Sonnet normalizer that never sees the
mapping rewrites both lists into one neutral wording; the owner guesses the
model on each pair and the guess rate is tracked (near 50 percent means
blind enough; well above means a known bias, recorded with the result).
Alternatives: (b) schema and guess tracking only, cheaper and leakier; (c)
accept the leak and disclose it.

**New models (fix item 25), OPEN as ADK-127.** Verified 2026-11-10 (session
bf9f1c8d): in Claude Code 2.1.322 the alias `fable` still means Fable 5.1, a
main session started with the full model ID runs 5.2, and the Agent tool
takes aliases only, so a session cannot delegate up to 5.2. Recommendation:
run Fable 5.2 work as a main session the owner starts with the full ID, and
make the first "a new model shipped" comparison a re-run of the 11-10 L4
re-think brief on 5.2 against the 5.1 result. Any stage that needs 5.2 tells
the owner before it starts.

**Control on delegating at all.** Occasionally the dispatching session also
does the delegated job itself, so the kit's premise (delegation saves the
main window at little quality cost) is measured rather than assumed.

**Metrics** per job class and model:

1. Quality: confirmed findings, false findings, confirmed misses, escapes.
2. Tokens, and for scarce models (Fable) plan quota as its own column.
3. Wall time.
4. Supervision cost: a weighted error count plus nudges. Weights (finding
   U5, ADK-118): confessed 1, called by the owner 2, found by a reviewer but
   not confessed 3, escaped to live use 5. The owner: "we need to adjust the
   weighting up on unconfessed errors", and on these weights, "Your proposed
   weights look good." The confession rate is reported as a positive, so the
   metric no longer rewards staying quiet. (The owner's Opus 5 session,
   about 20 confessed and fixed errors, is the case this metric exists for.)
5. Cost per accepted outcome: price-weighted tokens plus rework plus
   supervision, divided by outcomes that held up; and cost to first
   decision per job class (the "+15%" measure).

**Value of a check** (a review, a stop-loss, a hook): catches times the
severity-weighted cost of the escape it prevented, minus the check's own
cost. Severity weights come from the owner's marks.

**Routing change rule.** A challenger replaces the routed model for a job
class when the sequential rule above says so on replays and no live blind
pair in that class contradicts it (a confirmed severity-1 miss). Live pairs
veto; replays decide. The routing table records the change, its evidence
and the threshold version. Every change is reversible by the same rule.

### L5. Rule loop

- Each retro's proposed changes become register rows with evidence links.
- The owner decides by ID. Adopted changes are edits to agent definitions,
  the brief template, the routing table or the hooks, each with the metric it
  is expected to move.
- A monthly roll-up reads the L0 files: recurring failure classes, catch
  attribution trend (catches should move earlier and to cheaper catchers),
  escape rate, per-model supervision cost, and whether adopted changes moved
  their metric. A change that moved nothing is proposed for removal.
- Each month's real incidents add one or two fresh golden cases and replay
  tasks, so the set does not go stale or get overfitted.

## 5. Decisions already made

| ID | Decision |
|---|---|
| ADK-072 | Extend the existing evals, do not build beside them |
| ADK-074 | Log errors as they occur, no hiding; show the owner to confirm or add; an explicit way to call an error |
| ADK-075 | 15 to 20 percent of delegated work run as blind double-model pairs, Fable cost tracked; kept at the floor of one live pair a week by ADK-119 |
| ADK-076 | `ERR:` prefix with a prompt hook; ERR1 critical, ERR2 moderate, ERR3 trivial; confession script; "Errors I made" section; unconfessed scan |
| ALL-077 | 365-day transcript retention and a frozen golden store (done on the PC) |
| ADK-078 | At most 2 Fable pairs a week, reviews only; revised by ADK-119 to replays plus one live pair |
| ADK-079 | `Override: <check> <reason>` lets a denied dispatch through, logged and shown in the retro |
| ADK-116 | Overread "say 20 minutes, 30 in an exceptional case for critical work"; pair grading outside it |
| ADK-117 | Stale retro is severity 1; mini-retro at checkpoints |
| ADK-118 | Error weights confessed 1, owner-called 2, reviewer-found unconfessed 3, escaped 5; "Your proposed weights look good." |
| ADK-119 | "119 yes except 3: keep 1 live blind pair weekly": replays from the golden store, sequential rule, cost to first decision, sprint variant, 30 min/week L4 grading line |
| ADK-120 | "120 Yes": claims drawn by script, weighted and seeded; severity floor by script |
| process | Design here; builder check; Fable and Opus reviewed it blind as the first pair (P-001, all 20 findings graded real); this revision; a fresh Opus session writes the plan; Sonnet executors per gate, fresh reviewer per gate |

Open choices this design depends on are listed in section 8c.

## 6. Constraints

- Claude Max until about 2026-12-22, then possibly Pro; the design and its
  quotas must still work on Pro (owner, 2026-11-10). No Anthropic API keys:
  no programmatic runs outside Claude Code sessions. Fable quota is scarce.
- Owner overread at most 20 minutes per session, 30 for critical work; pair
  grading on its own 30 minutes a week.
- Records from every machine carry the L0 machine fields; raw transcripts
  never leave their machine.
- Public repository: no paths, addresses, names or session text in tracked
  files (`tests/run-tests.sh` floor plus the leak guard).
- Hooks run the installed copy, outside an executor's reach (DESIGN.md
  principle 4).
- Windows PC first. Line endings LF in the repo.
- Agent caps: executor 60, reviewer 40, scanner 30, browser-checker 25 turns.
  A brief's budget must fit under them.

## 7. Suggested gates (the plan decides)

1. Live probes first (L1 list: Agent payload, UserPromptSubmit, deny on a
   background dispatch, SubagentStop on a cut-off, PreCompact). Then L0
   records with the machine fields and profile row: dispatch-ledger script
   over the golden store (actual model, turns, cost, non-kit events),
   Contradictions tally, outcome command, `ERR` hook, `kit-error`, handback
   "Errors I made" parsing, findings parser.
2. L1: the one Agent hook (record, gate, sampler stub), brief snapshots,
   budget in turns, and D2b merge; G-01 to G-03 as tests.
3. L2: mini-retro rule, claim extractor proved on the golden store, retro
   generator and capped overread packet; first real retros.
4. L3 regression suite over G-01 to G-06 (pinned cap, annotations).
5. L4: routing table, sandboxed single-commit replay with one hand-checked
   transcript, then replays per job class and the weekly live pair with the
   blinding chosen in ADK-121.
6. L5 monthly roll-up.

## 8. Left to the builder

File layout inside the data store, exact JSON field names beyond those
above, the correction-signal patterns for the scan (tuned later by owner
marks), how the retro generator splits script and model work, and the order
of D2c to D2f after the first month of data.

## 8a. Calls made after the builder check (designer's calls, owner may override)

A fresh builder read this document on 2026-11-08 and asked questions. Nine
calls below were settled by the designer; two went to the owner (section
8b). Calls 3, 4, 6 and 7 were revised on 2026-11-10 by the review findings
named in them.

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
   as in L1. A brief given as a file path is read from the file. No
   parseable budget is a WARN, never a deny (fail open). Only a parsed
   budget above the cap, a write asked of a read-only agent, or a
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

## 9. Risks

- Replays cover reviews and scans only; they may not predict design,
  writing or executor quality.
- Hindsight: a replay that can see later commits or notes grades itself
  with the answer in hand. The sandbox and the hand-checked transcript
  guard it; until that check passes, no replay result counts.
- Git history as the grader misses findings nobody ever fixed or re-found,
  so a real finding can be scored false. Only challenger-only findings reach
  the owner, which is where that error would matter most.
- Blind grading costs owner time; it has its own 30-minute weekly line and
  never enters the ordinary overread. Blindness is only as good as ADK-121's
  answer; the guess rate shows how good.
- Job-class tags are the dispatcher's judgement and may drift.
- The scan will flag planned refactors as reversals; its false-positive rate
  is reported so it can be tuned.
- Six replays per decision is a small sample. Thresholds are v1 and every
  routing change is reversible by the same rule.
- The claim extractor may miss claims phrased in an unusual way, and then
  the drawn sample under-represents them; it is proved on the golden store
  first and its misses are counted from owner marks.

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
