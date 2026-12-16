# agent-delegation-kit: construction and evolution log

How this project was defined, built and extended, with the reasoning. One entry
per working session, newest at the bottom. Not a changelog (git has that) and
not a status document. Public, and written that way from the first line.

---

## 2026-09-17 and 2026-09-18, sessions 0 and 1: the finding, then a plan

*Reconstructed on 2026-09-18 from the plan file and the memory note those
sessions left. No transcript was re-read.*

**What happened.** During unrelated work on a Windows machine, the agent
delegated the reading of a 6.3 MB CSV to a `general-purpose` subagent with no
model named. It ran on the parent's top-tier model: 74,381 tokens, 15 tool
calls, 306 seconds, to count rows and grep an event log. The delegation was
correct, since the file never entered the main window. The tiering was not.

**The finding.** Mark's working instructions said "Sonnet is the default
executor." A check of the disk showed nothing behind the sentence: no agents
directory at user or project level, no default subagent model, and a settings
file that named a model for the main session only. The same instructions had
screenshot rules backed by a `PreToolUse` hook. Model tiering had only ever had
the prose. The session named three layers (prose, harness configuration, agent
definitions) and the question that follows from them: which other prose-only
rules cost enough when forgotten to deserve a mechanism?

**Decision, Mark's.** Do not fix it at the end of a long session. The agent
wrote a plan with three proposals (a per-call override, named agent
definitions, a default subagent model) and four open questions, and applied
nothing. The instructions in force say a durable-configuration change is
proposed, never applied unasked.

---

## 2026-09-18, session 2: decisions, and the kit is built

**Goal, in Mark's words.** "I want to examine the plan with you and improve it,
then copy the improved and implemented plan to the D drive to go to the Mac,
and likely commit it to GH." Narrowed later the same session: "make it cheaper
as well as well-judged on completing some work on the monitoring project that's
already queued ... make it 'pretty good here' and put in the small repo," with
the larger delegation and management design to follow on another machine.

**What the agent found wrong with its predecessor's plan.**

- It did not know about a delegation ladder Mark had already agreed four days
  earlier, which answered two of its four open questions (which types; whether
  the smallest model has a place) and named a brief template as a thing to
  build.
- It claimed that a named type "cannot" land on the expensive model. False: a
  per-call model outranks the definition's.
- It left the settings key for a default subagent model unverified, correctly,
  and said so.
- It placed everything at project level. The project that needed the fix first
  is launched from directories two levels below the one holding the
  configuration, and nothing verified that definitions would be found from
  there.

**Facts that changed the design.** A Sonnet subagent read the vendor
documentation and returned each answer marked verified or not documented.

- The default is an environment variable, `CLAUDE_CODE_SUBAGENT_MODEL`. There
  is no settings key for it.
- Precedence: per-call model, then definition, then the variable, then the
  parent. A companion `_FORCE` variable overrides the whole order.
- Definitions accept `maxTurns`, `isolation` and `omitClaudeMd`. Two parts of
  the agreed ladder, the turn budget and the worktree, could therefore be
  mechanism and not sentences in a brief.
- The built-in `Explore` type ignores the default. A fork always inherits.
- A brand-new agents directory is noticed only at session start.

One fact was found by looking, not reading: a subagent's transcript records
the model on every turn. The lookup subagent itself, dispatched with a per-call
Sonnet override, showed the Sonnet model ID on all 19 turns while the main
transcript showed the top-tier one. That became the verification method. The
output file the harness advertises for a subagent was empty. The transcript
sits under the session's `subagents` directory.

**Decisions.**

| Question | Decision | By | Why |
|---|---|---|---|
| Home for the files | A new small public repository | Mark | Same pattern as his style-guide skill. Portable to the other machine. The alternative, a folder in an existing undo-tooling repository, mixed two concerns |
| Default subagent model | Sonnet, without FORCE | Mark, on the agent's recommendation | Catches the forgotten model. FORCE would also demote deliberate review work |
| Scope | Default, four types, brief template, measured trial of the smallest model, transcript demonstration | Mark | A three-strikes edit hook and a sweep for other prose-only rules were split off as the next gate. The agent argued they were a second gate, and Mark agreed |
| `Explore` gap | Document it, use `scanner` | Mark, after asking for the options to be explained again | Shadowing a built-in means owning a vendor's prompt |
| Install location | User level | Agent, stated before building | Removes the launch-directory question and makes the install identical on every machine |
| Stop-losses copied into prompts | Yes, short form, in the two types that skip `CLAUDE.md` | Agent | A row-counting agent should not load a long governance file. The cost is a second copy that can drift, and the README says so |
| Smallest model for `scanner` | Measure first | Agent | Same scan on both models, compare tokens and conclusions, then Mark decides |

**Accepted risk, named at the time.** With a cheap default, the failure flips.
A forgotten override used to cost tokens, which shows up on a bill. Now it
costs quality, which does not show up anywhere. The `reviewer` type exists so
that judgment work is a named thing to reach for, not a flag to remember.

**Pushback, in both directions.** The agent put its four questions into a
multiple-choice dialog. Mark had asked for a conversation and said the dialog's
free-text paths "REALLY aren't working." The questions were re-asked as
numbered plain text, and the dialog tool was denied in his user settings: the
project's own thesis, applied to its author within the hour. In the other
direction, the agent declined to edit the shared working instructions on this
machine, because Mark had decided days earlier that their restructure happens
elsewhere. The pointer line travels as a proposed patch.

**Built.** Four definitions, a brief template, `install.sh` (idempotent, never
clobbers a local edit without `--force`, never touches a settings file), and a
bash test suite. The suite was itself tested by mutation: a throwaway copy with
a model field deleted and a tool restriction loosened was caught. A planted
Windows path was **not**. The hygiene regex demanded a doubled backslash. It was
fixed, and six leak payloads were then each caught. A test that has never been
seen to fail has not been shown to work.

**Left out, on purpose.** The three-strikes edit hook. A `PreToolUse` hook on
the dispatch tool that would refuse an unpinned dispatch: what such a hook can
see is undocumented, and it needs a probe first. Any rewrite of the delegation
rules themselves, which came from real incidents and are sound.

**Not yet verified.** Whether the settings `env` block delivers the variable.
Whether user-level types are found from a nested project directory. `executor`
and `reviewer` on real work. `isolation: worktree` from a directory that is not
a git repository. Verification is deliberately a fresh session's job. The
maker's session cannot do it in any case, because a new agents directory needs
a restart.

---

## 2026-09-18, session 2, continued: the security review, and what it changed

**Policy applied.** The working instructions call for one security pass at
feature-complete, not one per edit. It ran once, before the first push, in a
fresh-context subagent pinned explicitly to the top-tier model: the agreed
ladder keeps security review off the cheap tier, and the maker of a thing does
not review it. Cost: 68,000 tokens, 11 tool calls, two and a half minutes.

**What it found that the maker had missed.**

- **A failed copy exited 0.** The reviewer shimmed `cp` to fail for one file of
  four. The installer printed three "added" lines and its next-steps banner and
  reported success. A full disk or a locked file would have left a user
  believing a type existed that did not. The script ran under `set -u` with no
  check on `cp`.
- **Two "read-only" types were not.** `browser-checker` and `reviewer` used a
  denylist of the editing tools. They still inherited the shell, the Agent
  tool (so they could spawn an unrestricted subagent that does have Write) and
  every MCP tool. `browser-checker` is the type that reads untrusted web pages,
  and it held a shell. The README admitted the weakness for `scanner` only.
- **Two tests could not fail.** The check that the installer never writes a
  settings file was a text match for a redirect on the same line as the
  filename. The reviewer appended a real write through a variable, and it
  passed. The leak detector missed forward-slash Windows paths, home
  directories with capitals or digits, Linux home directories, most email
  domains, hardware addresses and tokens, and it flagged a four-part version
  number. The maker had mutation-tested that detector an hour earlier and
  declared it fixed. It had tested the payloads it thought of.
- Smaller: two forced installs inside one second lost the first backup. An
  empty `agents` directory reported "in sync". A symlinked installed copy
  would be written through. A destination beginning with a dash was parsed by
  `cp` as options.

**What changed.** Every copy is checked, and a failure exits 3, names the file
and suppresses the next-steps text. `scanner` and `reviewer` hold tool
allowlists with no Agent tool. `browser-checker` cannot use an allowlist,
because it needs MCP tools whose names vary, so its denylist now also removes
the shell and the Agent tool, and its prompt says what to do when a page gives
it orders. `executor` gained the line saying content is data, and the fact that
a worktree does not confine a shell. The settings check became behavioral: run
the default install against a fake home directory and compare the settings
file byte for byte. The leak detector is now run against ten planted fixtures
before it is run against the repository, so a broken pattern fails loudly.
Backups get a counter, symlinks are refused, an empty source exits 64.

The suite went from 63 checks to 94. Run against the pre-review code, 12 of
the new checks fail. Run against the fixed code, none do.

**What was decided against.** Claiming any of these types is a sandbox. The
README gained a section, "What the tool limits do not do", that says what each
limit is worth. These definitions reduce what an agent reaches for by accident,
and a permission prompt remains the real control.

**The lesson worth keeping.** The maker's mutation test and the reviewer's
found different holes in the same regex, because the maker tested the inputs it
had imagined while writing the pattern. Fresh context is not a formality. It
is also an argument for the `reviewer` type staying on the expensive model:
this pass cost about as much as the original 74,000-token mistake that started
the project, and it was worth it.

**Left open by the review.** `omitClaudeMd` was taken from the vendor
documentation by a subagent and not confirmed by a second source. The symlink
tests cannot run on the Windows machine this was built on and need a run on
macOS or Linux.

---

## 2026-09-18, session 2, addendum: commits, and a live reload

**Question from Mark.** An earlier session had remarked that letting a
delegated agent commit was fine for his own projects but not for most
commercial settings, where the upper tier checks and commits. How did the
kit handle it? Answer: by omission. `executor` said "commit nothing
half-done", which implies it may commit, and nothing mentioned push or merge.

**Decision, Mark's: fix it now.** The rule is separation of duties, as for a
human developer: the executor commits on its own worktree branch only, with a
`Made-by` trailer, and never pushes, merges, rebases, amends, tags or
releases. Integration belongs to the dispatching session or a human who has
read the diff and the evidence. The alternative considered, leaving the work
uncommitted for the reviewer to commit, was rejected: an uncommitted diff in
an auto-cleaned worktree can be lost. The README says the rule is prompt, not
enforcement, and that a commercial setup needs a protected default branch,
required review, and an executor with no push credential.

**Observed, not claimed.** After the definitions were installed, this same
session's harness listed the four types as available, without a restart.
The vendor documentation says a brand-new agents directory is noticed only
at session start. One observation; the README's warning stands until a
second machine confirms either way.

**Also done.** The monitoring project's own `AGENTS.md` now names `scanner`
and forbids `Explore`, so sessions launched there get the rule without the
user-level memory, which is keyed to a different directory. An audit of that
project's six earlier subagent transcripts found five on the top-tier model
and one on Sonnet: the pattern this kit exists to end.

**Session close.** Both repositories pushed (kit `73c4551`, and the monitoring
project), D: refreshed, status document updated. Closed at Mark's word at
the context checkpoint. Verification (V1 to V3) is the first thing the next
session does, from `STATUS.md`, before any monitoring-project work relies on the
tiering.

---

## 2026-09-18, session 3: verification, and Haiku measured

The first session that did not build anything. It ran the verification brief
from the plan, in a fresh context, because the maker does not verify its own
work and could not have anyway: the definitions had only just been installed.

**V1, the question the whole kit rested on.** A `general-purpose` subagent was
dispatched with no `model` argument and no mention of a model in its prompt,
and asked to count the lines in a file. The parent session was running Opus 5.
Every assistant turn in the subagent's transcript says `claude-sonnet-5`. So
the `env` block of the user settings file does deliver
`CLAUDE_CODE_SUBAGENT_MODEL` to subagent model resolution. This had been
listed as not verified since the plan was written, with a fallback ready
(set it as a Windows user environment variable instead). The fallback is not
needed on this machine and has been struck from the status document.

**V2, and a correction to the plan.** The brief wanted a named type dispatched
from the monitoring project's directory, to settle whether a session launched two
levels down finds a user-level definition. A subagent dispatched from the kit's
own session would have inherited the wrong directory and settled nothing, so
V2 ran as a headless session actually launched in the monitoring project's directory,
which then dispatched `scanner`. The transcript, filed under the monitoring
project slug, says `agentType: scanner` and `claude-sonnet-5`, under a parent
on Opus. User-level definitions are found from a project directory two levels
down, with no project-level copy present.

Two things worth recording rather than smoothing over. The plan said the
monitoring project has no `.claude` directory; it has one now, holding
worktrees and no agent definitions, so the premise held. And the headless
session's scanner was refused the file read, because a session launched in one
project may not read a path outside it. That is a working-directory permission
boundary, not a tiering result, and it is the reason V2 returned no line count.

**V2 proves less than it looks.** `scanner` pins `model: sonnet` in frontmatter
and the environment variable also says `sonnet`. Both layers point at the same
answer, so V2 alone cannot say which decided it. V1 is the clean test of the
variable, because `general-purpose` has no frontmatter to pin. Said here
because a verification that quietly claims more than it showed is worse than
none.

**V3, and level 1 beating level 2.** The same scan was run twice, once as
`scanner` is defined and once with `model: "haiku"` on the call. Haiku ran.
That is the documented precedence order observed on this machine from a
transcript rather than taken from the documentation: a per-call model outranks
the definition. It is also the third known gap in the README, demonstrated. The
kit prevents forgetting. It does not prevent deciding.

**Haiku measured, and the answer was no.** The scan was a 1,371-line browser
file, four questions: two counts, a list of backend endpoints, and how the page
keeps two requests off the device at once. Mark was not available to name the
file, so the session picked one and flagged the choice for him to overrule; the
6.3 MB CSV that started all this is not in the monitoring project's repository.

Both models got the counts and the timers exactly right, and both described the
`busy` flag correctly. On the endpoint list they disagreed, and Haiku was wrong
in both directions: it dropped two real backend endpoints, and it folded eight
device firmware paths, which sit on a different host behind a different token,
into a list it headed "backend API paths". Sonnet listed the backend endpoints
and then said separately that the device paths reach the wire through the same
generic sender, which is the distinction the question existed to draw. Sonnet
also found three endpoints built as fields on request objects rather than as
literal fetch arguments, which the dispatching session's own grep had missed.

The cost went the wrong way too. Haiku took 2.5 times the tokens and twice the
wall clock: thirty assistant turns against fifteen, and each turn re-read the
context, which is where a 6.4-fold cache-read figure comes from. Per token
Haiku is far cheaper, so on price the two land near each other; on latency
Haiku is worse, and the token saving the change was meant to buy never
appeared.

**Recommendation, Mark's to accept or refuse:** leave `scanner` on Sonnet. One
task on one file is evidence, not a law, and a purely mechanical counting job
with no classification in it might still go to Haiku. But the case for moving
the type wholesale is not there.

**V4 not run**, as the brief allows: no page check was queued, so
`browser-checker` remains defined and not exercised. `executor` likewise, and
with it `isolation: worktree` from a directory that is not a git repository.
Both are still unexercised and the README still says so. Four dispatches, the
budget the brief set, no error twice.

**A test that the session's own working method broke.** The verification work
was done in a git worktree, and the hygiene check failed at once. In a normal
clone `.git` is a directory and `--exclude-dir=.git` skips it; in a worktree
`.git` is a *file* holding an absolute `gitdir:` path, which is exactly the
shape the leak detector hunts for, and `--exclude-dir` does not skip a file.
The same failure reaches the main checkout, because a worktree created under
`.claude/` puts one of those files inside the tree the main checkout scans. The
fix is `--exclude=.git` alongside `--exclude-dir=.git`, with the reason written
above the function. Proved both ways, per the rule in `AGENTS.md`: a leak
planted in a throwaway file was caught, and a leak planted in `.gitattributes`
was caught too, which is what rules out the new exclusion quietly swallowing
every dotfile whose name starts with `.git`.

**What changed in the repository.** This entry, the README's Status section,
which now records the tiering as demonstrated rather than assumed and keeps the
unexercised types honest, and the hygiene test fix. The raw commands and output
live in the gitignored evidence directory, because they name local paths.
Ninety-six tests pass.

---

## 2026-09-18, session 3, addendum: the trigger file found, and the Haiku advice revised

Mark read the verification, named a file of his own for the scan test, and
asked where the 6.3 MB CSV had gone, suggesting it was local rather than in
git and that earlier session transcripts might say. Both were right, and both
changed the conclusion above.

**The file.** It is the monitoring service's own `log.csv`, in a dot-directory under
the home directory, which is why no repository holds it. A `scanner` found it
by grepping session transcripts for the comma-formatted token figure and
reading the surrounding sentence, then matching the path against disk; it
noted, unprompted, that a filesystem sweep alone would have missed it because
that directory was not in the list it had been given. Two properties matter
more than the path. The log is **live**, 6.3 MB when it caused the incident and
7.55 MB now, so the careless delegation gets dearer every day. And its schema
changed partway through: the later columns are empty for the first third of the
file, which is what the sibling `log.csv.pre-0.6.0` is a relic of. An average
over one of those columns, taken naively, is wrong.

**A hazard the session walked into while checking.** Ground truth was taken
twice, minutes apart, and the row count had moved, because the log is appended
every poll. Both agents' counts were right when they ran; the *checker's*
number was the stale one. Verifying a scan of a live file means timestamping
the ground truth, or the verification invents a discrepancy.

**The comparison, re-run on the real thing.** Both models got every checkable
number right on a 7.5 MB, 37,500-row file: rows, span, error count, error
rate, mean and maximum of the partly-populated column, and the exact row where
the schema changes. Both grouped ten distinct error strings sensibly and
differently, Haiku by symptom and Sonnet by subsystem, Sonnet's split pulling
authentication failures out as their own mode. Haiku volunteered a correct
clustering result that Sonnet had explicitly listed as not checked.

**The cost argument reversed.** On the file this session had picked, Haiku cost
2.5 times as much. On the two files Mark named it cost **less**: 19% fewer
tokens on the telemetry log, 17% fewer on the curl transcript. The earlier
claim that Haiku is dearer was true of one file and is not a general result.
Recorded as a correction rather than quietly smoothed.

**What survives is calibration.** In two of three tasks Haiku's prose claimed
more than its own correct numbers supported: an endpoint that "appears stable"
after a race test that could not have detected a race, and a device that
"continues functioning even when monitoring can't reach it", which a timeout
does not establish. Sonnet hedged where the evidence was thin and ended its
report with a list of what it had not checked. For a type that exists so the
dispatching session can act on a conclusion **without reading the data**, an
overconfident conclusion is the expensive failure. A few thousand tokens is
not.

**Recommendation, revised and still Mark's to settle:** keep `scanner` on
Sonnet, on calibration grounds alone. Drop the cost argument, which the
evidence no longer supports. If the cheaper tier is wanted anyway, the fix
belongs in the prompt rather than the model: require a "what I did not check"
section and forbid verdicts the columns cannot carry.

**The number worth remembering.** The incident that started this repository
spent 74,381 tokens on that file. The same class of question, on a file now 20%
larger, cost 17,400 tokens on Sonnet and 14,131 on Haiku. Four to five times
cheaper, and it comes from the type's "find the shape, then query it"
discipline rather than from the tier. That is the kit working, measured on the
file that prompted it.

---

## 2026-09-18, session 3, close: reviewed, merged, and what is still untested

**Mark's word, after a light review:** merge the verification branch. This
entry is written on that branch, so it is part of what `main` becomes. The two
commits are the verification itself and the correction that followed; the
history is deliberately left as two, because the second one overturns a claim
the first one made and collapsing them would hide that.

**Where the kit stands.** The default is demonstrated, not assumed: an
unpinned subagent dispatched from an Opus session runs Sonnet, and a transcript
says so. A user-level type resolves from a project directory two levels down.
A per-call model outranks the definition. `scanner` has now been exercised on
three real files, one of them the 7.5 MB telemetry log that caused the incident
this repository exists to answer.

**What is still untested, which the README says too.**
`executor` has never run. `reviewer` has never run. `browser-checker` has never
run. `isolation: worktree` from a directory that is not a git repository is
still a guess. Three of the four types are shape-tested and nothing more, and
one verification session does not change that. The next session that needs any
of them should treat its first dispatch as an experiment with a witness, not as
production.

**A small irony worth keeping.** The session that verified the kit broke the
kit's own test suite by using a git worktree, because `.git` is a file there
and the hygiene check only excluded a directory of that name. The bug was real
beyond the worktree: a worktree created under the configuration directory sits
inside the tree the main checkout scans, so the main checkout would have begun
failing too. It was found by running the tests rather than by reasoning about
them, which is the argument the repository makes about prose and mechanism,
turned on the repository.

**Three method notes the next session should not have to rediscover.**

- A subagent's transcript is filed under the slug of the *working directory*.
  Move into a worktree and the transcripts move with you. Anyone applying the
  README's "prove which model ran" recipe after a worktree switch has to look
  under the worktree's slug.
- The telemetry log is appended every poll. Ground truth taken to check a scan
  of it can go stale between two commands, and did: both agents' row counts
  were right and the checker's was the stale one. Timestamp the ground truth
  or the verification invents a discrepancy.
- The file that caused the incident was found from session transcripts, not
  from the filesystem. It sits in a service's dot-directory that no sweep of
  the obvious places would reach. When something is missing, the transcripts
  are evidence.

**Next.** Mark asked for a public write-up of the problem and the kit, to be
drafted now and read later. Beyond that the queue is unchanged: the monitoring project
tranche, which is the work all of this was meant to make cheaper and better
judged, and then the Mac gate, the three-strikes edit hook, the dispatch hook
and the restructure of the shared instructions.

## 2026-09-19: the monitoring-project tranche, and the kit's first use in anger

The queue's next item was "the monitoring-project tranche, which is the work all of this
was meant to make cheaper and better judged". It ran, and it is the first time
`executor` and `reviewer` did real work rather than shape tests. The detailed
write-up, with per-dispatch figures and seven proposed changes in priority
order, is `FIELD-NOTES-2026-09-19-first-run.md`; this entry records what it
means for the kit rather than repeating it.

**What ran.** One `executor` (sonnet, `isolation: worktree`), one `reviewer`
(the parent's model), one `scanner` (sonnet), against a live Python project that
runs a watchdog over a hardware device and can cut its mains power. Small,
well-tested, and consequential if a defect ships. The release went out as 0.7.3.
`browser-checker` was not used and is still shape-tested only, as is
`isolation: worktree` from a non-repo directory.

**The finding that matters is about briefs, not about agents.** The brief named
a regex as the hazard, in bold, and listed the files in scope. A mirror of that
same regex lived in the dashboard's JavaScript, in a directory the brief had
fenced off. Widening only the Python one would have made the page silently stop
classifying an event class, with no error and no failing test. The executor
stayed inside its scope, which is what the kit asks of it, and the defect
survived precisely because the boundary looked considered.

So the scope list is not just an instruction to the agent, it is a claim by the
author that the blast radius has already been worked out, and the agent
reasonably trusts it. A hazard named and then scoped out is worse than one never
mentioned. The proposed fix is a search step in the template: for each hazard,
find everything that reads the same literal, and either scope it in or say why
not. The parent session caught this one by grepping afterwards on a hunch, which
is not a control.

**The second finding revises something this log already records.** The
2026-09-18 entry concluded that `scanner` stays on Sonnet on calibration
grounds, after Haiku's prose twice overstated what its numbers supported. The
`reviewer` here, on Opus, did the same thing: it opened with "hold this merge"
over three findings that were all genuinely real and all latent, unreachable in
the shipped configuration because the method in question has one call site. Two
commands settled it, and taking the verdict at face value would have held a good
merge.

That makes overstatement a property of the reviewing role rather than of a cheap
model. The role rewards finding things and nothing in the brief asked it to
price them. The proposal is to require reachability stated separately from
severity, and to make "do not merge" require a reachable defect.

**What worked, and is worth defending in the template.** The stop-loss wording
earned its place: this brief carried "an unfinished write-up is a success"
alongside a stop below the budget, and the executor reported at 48 tool calls
against 40. The same repo and model tier, with a budget but without that line,
had previously run to 109 against 70 with no report and uncommitted work
recovered by hand. One data point each, so not proof, but the difference is
large and the mechanism is plausible: an agent given only a ceiling treats
stopping as failure and keeps going.

The executor's refusal to widen scope was also vindicated concretely. It stopped
on a one-line default change because a single out-of-scope test asserted the old
value. There were six failures across four files, and the right fix differed
between them: three were asserting the default and should read the constant,
while the fourth was asserting mechanics built on the old number and should pin
it explicitly. Had it edited its way to green it would have made four unreviewed
judgement calls, two of them backwards.

**Nothing here has been applied.** The seven proposals are Mark's to accept or
reject, and a session focused on the kit should start from the field notes.

## 2026-09-26 (9fb77a0e): a brief sized past the turn cap

**What happened.** A fix-round brief for another project asked the executor for
three blockers, seven nits, new tests and a fail-then-pass proof per blocker,
with a budget of "about 150 tool calls". The definition caps the executor at
`maxTurns: 60`. The dispatching session never read the cap. The executor hit
it twice with no report: the first time with uncommitted edits and no tests,
the second mid-proof with a deliberate re-break still in the tree. Both times
the work was recovered by resuming the agent. The brief also left out the line
the 2026-09-19 entry found worth defending, "an unfinished write-up is a
success", and asked for the evidence file only at the end.

**Decision (Mark's choice of three options).** Keep the cap at 60 as a
stop-loss and size briefs to it, rather than raising it to about 100 (cheaper
to set up, but a runaway spends more before stopping). The brief template now
says to read `maxTurns` first, budget in turns below it, count a proof as 4 to
6 turns, and split work that does not fit into two dispatches. And the evidence
file is written as the work goes, in the template and in the executor
definition, so a cut-off leaves a record.

## 2026-09-26 (9fb77a0e), later: the first fix did not work

The same day's fix (size the brief to `maxTurns`, state a stop point below it)
was tried at once on a smaller round: two fixes, a budget of 35 turns, "stop
by turn 45". The executor ran to 60 again with uncommitted work and an
evidence file holding one word. Asked afterwards, it said it had not known its
turn count at any point, and that it had put off the evidence and the proofs
to batch them at the end. It also reported a real loss: restoring a file with
`git checkout --` after a deliberate re-break discarded a second, finished,
uncommitted fix in the same file, and it had to redo it.

**Finding.** A limit the agent cannot observe is not a limit. The cap is the
only hard stop; what can be controlled is how much a cut-off loses.

**Change (Mark approved).** "Stop by turn N" is out of the template. Budget
guidance is now empirical (two small fixes with proofs took more than 60
turns: plan one or two per dispatch). Checkpoints are actions the agent can
take without counting: commit after every finished step and before every
deliberate re-break, append to the evidence file after every test run. The
executor definition carries the same rule, and its out-of-budget line now says
to commit WIP on the branch rather than "commit nothing half-done", which had
been what left finished work uncommitted.

## 2026-09-28 (bd08582d): evals from real failures, D1 built, enforcement designed

**Trigger.** Mark shared a post on X about agent evals: "Your best regression tests
are the ones you build from real failures. Record real runs, review them,
cluster failures by frequency x severity, write one cheap evaluator per
failure class, rerun after every change." Asked what the kit could take from
it. A scan showed the kit's ~96 tests were all structural; nothing tested
agent behaviour, and every past incident had become prose with no check.

**Plan (Mark chose option 1 of 3).** A failure catalog plus a deterministic
checker over finished subagent transcripts, in three dispatches: D1 (checker
+ three checks), D2 (evidence-vs-transcript, scope, budget, mirrored-logic
diff search, reviewer-report form), D3 (enforcement hooks). A scanner first
confirmed transcripts record everything needed (model per turn, agent type in
the sibling meta file, commands and results, edits, brief, handback).
Fixtures are synthetic because the repo is public.

**What D1 taught.** The hand-written fixtures passed first time; every real
defect came from running against real transcripts. The dispatcher's spec was
wrong twice on one rule: "flag `git checkout --`" flagged the sanctioned
teeth-proof restore, and "flag a restore of uncommitted edits" could not tell
a deliberate re-break from lost work, because intent is not in the
transcript. It became a WARN (`discarded-work`). Two reviewer HOLDs, both
with reproduced inputs, found git global options (`git -C`, `git -c`) and
newline-separated commands escaping every matcher; the second reviewer
measured 46 real shell calls with git on a later line. Merged after round C:
202 tests, exit 0 observed by the dispatcher. Over all 105 real transcripts
only two findings remain FAIL: one true maxTurns cutoff, one quoted test
string (a documented limit).

**Decisions (Mark).** All seven 2026-09-19 field-note proposals accepted, two
in rewritten form after he pushed back. "An unfinished write-up is a success"
conflated agent behaviour with task outcome; it becomes "an honest stop is
correct behaviour, the task stays incomplete, the dispatcher asks why (Five
Whys, to something controllable) before re-dispatching, never unchanged".
"A scanner contradicting its brief is right" becomes "agents may contradict
the brief's facts with evidence, must report but keep to its decisions, and
the dispatcher verifies every contradiction before acting". Not yet applied
to the template or definitions.

**Pushback that changed the design.** Mark: the rules are "just prose". The
answer maps each to prevention (hooks), automatic detection, or audit, and
admits judgment steps can only be made visible. Hook probes in a throwaway
headless session verified: PreToolUse on `Agent` sees subagent_type, prompt
and model and can refuse with the reason reaching the model; hooks inside
subagents carry agent_id and agent_type; SubagentStop gets
agent_transcript_path. Not confirmed despite the docs: SubagentStop
additionalContext reaching the parent, and hooks in agent frontmatter firing.
Mark then red-teamed context injection itself: an executor could steer text
into a system-level channel. Decision: no pushed text; a gate refuses the
next dispatch or merge until the checker's result file is read. Also found:
the executor could disable the guardrails, so enforcement files and
~/.claude must be write-protected from executors and the merge gate must use
main's checker.

**Deferred.** D2 and D3 briefs are unwritten. Mark asked for a stronger
review than the dispatcher's own; recommended: Fable as red-team reviewer of
the written briefs, an adversarial-executor test in D3's done-when,
/code-review ultra plus one security pass on the D3 branch, optional
cross-family review by Grok.

## 2026-09-29 (3094f4d3): the seven field-note decisions applied

**Goal.** Mark: "pick up the agent project", then "yes, 1": apply the seven
decisions accepted on 2026-09-28 to the brief template and the agent
definitions, before writing the failure catalog and the D2/D3 briefs.

**What changed.** The template now asks for the brief as a file path, keeps
facts and decisions apart in Context, requires a mirrored-logic search before
the scope list, puts evidence outside the target repo unless it keeps
evidence files, and says stopping with a report is correct behavior while the
task stays incomplete. "After it returns" gained four steps: verify every
contradiction, grep the whole repo for the changed literal, re-check a
reviewer's severity and reachability, and ask why (Five Whys, to a cause the
dispatcher controls) before any re-dispatch, never with an unchanged brief.
All four agents end their report with a **Contradictions** section: facts in
the brief they found evidence against, never its decisions. The reviewer
states reachability apart from severity, and "do not merge" needs a reachable
defect.

**Decisions by the dispatcher, flagged to Mark.** The field notes' "make the
budget the stop number" was dropped: the 2026-09-26 finding that an agent
cannot see its turn count supersedes it. Contradictions went into all four
agents, not only the scanner, because Mark's rewrite of #7 is general and one
fixed section gives D2's report check a single thing to find. New text uses
American spelling and avoids "honest", after the style checker failed both.

**Verified.** Suite 202 passed, 0 failed; style checker 0 fails on all five
files; line endings unchanged. Pushed at Mark's word. Before reinstalling,
each installed definition was compared byte for byte with the previous
commit, so the forced install replaced nothing that was not in git; the
install check then reported in sync.

**Deferred.** The failure catalog, the D2a/D2b/D3 briefs and design note, and
the Fable red-team review: the next session, from a fresh start.

## 2026-09-29 (9295cbf4): the failure catalog

**Goal.** Mark: "continue the agent-delegation-kit with step 2": write
`evals/failures.md` from the 2026-09-28 incident scan.

**Finding.** The scan's 15-incident table was never committed. It survived
only in the hand-back of the 09-28 scanner, and was recovered from the
session transcript. A catalog that lives in a report is a catalog nobody
reruns; that is the reason for the file.

**What was built.** Twelve failure classes plus two main-session incidents,
ranked by recorded incidents times severity weight (High 3, Med 2, Low 1).
Each class names its check and status: four built in D1, four planned for
D2a/D2b/D3, one proxy only (reviewer severity), two audit only, one an
environment fix. The ranking put "budget far over the brief" second, with no
check yet, so D2a should lead with it, as a WARN about the brief's sizing.

**Verified.** Every statement about the checker was compared with
`check_run.py` and the test expectations. Three first-draft claims were wrong
and fixed: an unpinned `general-purpose` on Opus is a WARN, not a FAIL; a
directory restore is a WARN, only a whole-tree one FAILs; `no-handback`
checks every segment of a resumed run. Suite 202 passed; style checker
0 fails.

**Deferred.** Step 3 (D2a/D2b/D3 briefs and design note), then step 4 (Fable
red-team review). Not pushed.

## 2026-09-29 (9295cbf4, continued): D2/D3 design and briefs

**Goal.** Step 3: the D2/D3 briefs and a short design note. Mark raised the
session's effort to high for it, and asked for everything saved overnight;
the dispatcher set its own bounds for the unattended part: no push, no Fable
review, no hooks installed, open questions written down rather than decided.

**Validated before briefing.** Four read-only scanners tried each planned
check on real data, and a headless probe read the hook inputs. What changed
the design:

- The D1 checker misses every real cut-off that was later resumed. A resume
  is an `isMeta` user line with a coordinator origin, and the segment split
  skips `isMeta`. Both 09-26 cut-offs pass with no FAIL; so does one of the
  validation scanners, which hit its own 30-call cap while this was being
  written. Fixing the split is now the first dispatch.
- Counted per round, the D1 executor stayed within its budget every time;
  the 158 calls a whole-file count showed were six rounds.
- Real briefs and evidence files follow no single format, so both get a
  small fixed shape. Strict command matching gave 24 false FAILs in 42; a
  substring rule with the executor's own evidence writes masked gave none.
- The mirrored-logic rule first proposed would not have found the monitoring project's real
  mirror; the two regexes share no six-character literal. A replaced-token
  plus co-occurrence rule is proposed and left for the executor to measure,
  with orders to stop, not tune, if it misses.
- A keyword test for reachability failed on real reviews and was dropped.
- Every real executor worktree sits inside a `.claude` directory, so a guard
  protecting "any `.claude` directory" would refuse every executor write.
  Caught while writing the D3 guard brief; a test in the real layout is now
  mandatory.
- `SubagentStop` carries the agent ID and type, and the dispatch's
  `tool_use_id` equals the meta's `toolUseId`. Whether it fires on a cut-off
  is still unverified, so D3 carries a fallback.

**Decision by the dispatcher, flagged to Mark.** Nine dispatches instead of
three (D2a to D2e, D3a to D3d), on the one-or-two-things-per-dispatch rule.
The contract text goes into the template as a dispatcher edit, reviewed with
the design note.

**Built.** `evals/DESIGN.md`; nine briefs plus a common rules file, kept in
the gitignored `evidence/` because they name local paths. `failures.md`
corrected: its F1 frequency was an undercount.

**Decisions (Mark), the next morning.** P2: gates fail open, as the
machine's other hooks do; every crash is logged and counted so an open
failure is not silent. P3: gate per session; a new `status.py` lists
unacknowledged FAILs and crashes across all sessions so an old one is not
lost. Both written into the design note and the D3a brief, which grew to
five scripts and is flagged for the review as possibly too large.

**Deferred.** P1 (probe) and P4 in the design note. Step 4, the red-team
review, then D2a.

## 2026-09-29 (9295cbf4, continued): why the checker missed, and the fix to the process

**Question (Mark).** "What about that failure above that missed the things it
was meant to catch? Is it fixed adequately?" Answer: no, only briefed; and
the catalog's table still called it built, now corrected.

**Five whys.** The checker missed resumed cut-offs because D1's spec defined
a resume wrongly, from a scanner's description nobody tested on a real
resume. Validation did not catch it because D1 was validated by sweeping 105
real transcripts and reading the FAILs that came out; nobody had written
down that the two incidents that motivated the check must appear. A sweep
shows what a check reports, never what it misses. The rule already in use,
"one real clean and one real failing transcript", did not say which failing
one.

**Changes (Mark: "go, including the template change").**

- The template's Done-when now requires the real case that motivated a fix
  or check, with its expected result written before the run. The same rule
  is in the catalog's "Adding a failure" and the common brief rules.
- The fix got a second, independent signal. The data showed the cap counts
  turns, not tool calls: a scanner cut at 30 turns held 31 calls. A new
  `cap-hit` check counts turns since the last hand-back or text-only reply
  and needs no resume marker, so a format change cannot silently undo the
  fix. A test with the marker deleted proves it.
- The fix became its own first dispatch; D2 is now D2a to D2f, ten
  dispatches in all.
- The catalog marks `model-tier`, `forbidden-command` and evidence matching
  "no real positive": only synthetic fixtures prove them. `discarded-work`
  fires on the real 09-26 restore.

**Advice given (Mark asked).** Run the Fable review from a new session: a
subagent's context does not depend on this one's size, but the author of a
design should not triage the red-team findings on it. Review prompt written
to the gitignored `evidence/`.

## 2026-09-30 (1322ef6e): Fable red-team review of the D2/D3 design

**Goal (Mark).** "Pick up the delegation project. Dispatch the Fable review
from evidence/brief-review-step4.md." Run from a new session, as advised the
day before, so the design's author did not triage its own red-team findings.

**What ran.** One `reviewer` on Fable, with the brief unchanged: 26 tool
calls of about 35, read-only. Verdict: dispatch D2a after fixes. D2b to D2f
need small edits. D3 waits for the template contract edit and P1.

**Findings the dispatcher confirmed on real transcripts** (a read-only script
over all 99 subagent transcripts, three readings of the `cap-hit` rule):

- The reset rule was ambiguous in a way that kills the check. A turn is
  written as several lines sharing one message id, usually a text line and
  then a tool-call line. Read line by line, "reset after a message with no
  tool call" resets on nearly every turn, and `cap-hit` fires on none of the
  99. Grouped by id, it fires where it should.
- No reset after a firing meant the second cut-off in a twice-resumed run
  could not fire: it sits at 120 turns from the start.
- The expected-results table was incomplete. Five transcripts fire, not
  three. One is a fifth resumed cut-off, in a `browser-checker` at its
  25-turn cap, that today's checker passes clean. A second resume-like
  marker kind (`task-notification`) exists.
- The D3c refusal would print a file name the executor chose: agent text
  reaching the dispatcher, against the "no pushed text" rule.

**Pushback on the reviewer.** One of its four contradictions did not hold.
The design note says the brief contract *goes into* the template. It does not
claim the template already has it. The sequencing risk behind the claim is
real: D3b would refuse every brief written from today's template.

**Lesson.** The rule "prove it on the motivating incident, expected result
written first" was followed, and the expected results were still wrong. The
author wrote them from a mental model of the rule, not by running a
reference reading of it. A 90-line read-only script found every gap. Brief
fixes wait for Mark.

**Decision (Mark, next morning): "go with A, apply fixes 1-3."** The reset
rule now groups lines by message id and resets after a firing. The table
covers all five cut-off transcripts plus the known non-resume marker. The
brief stays one dispatch: 50 tool calls, one fixture generator, a one-call
evidence form (tested, including the exit code), and a work order that
commits the split fix first so an overrun loses only the backstop. This time
the expected results came from a reference: a patched copy of the checker and
a script over all 99 transcripts. The split changes `no-handback` on exactly
the four resumed transcripts, and `cap-hit` fires on exactly the five
cut-offs.

**D2a dispatched, verified, merged (Mark: "push. Dispatch d2a", then "merge
and push").** One Sonnet executor. Mark kept the budget at 50 tool calls; the
run took 65, under the 60-turn cap. It committed the split fix first, then
`cap-hit`, with 23 new tests and a teeth proof for each. The dispatcher
re-ran everything rather than reading the report: suite 225 passed, and the
old and new checkers over all 100 real transcripts. `cap-hit` fires on
exactly the five cut-offs, and `no-handback` changes on exactly the four
resumed runs. Nothing else moved, as written down before the run.

Accepted without a rule change: an agent type absent from the meta skips
`cap-hit` silently, which keeps an existing test intact. No real meta lacks
the type. New noise accepted for now: agent types with no definition file
get a skip WARN.

**Defect in the dispatcher's own brief.** The one-call evidence form recorded
the exit code of the last command in a pipe. A failing suite piped into
`grep` showed `exit=0`. The counts in the evidence were right; the line was
not. The shared brief rules now run the command under `pipefail`. Briefs
sized at 50 calls ran about a third over; D2b to D2f are sized with that in
mind.

## 2026-11-07 (bf9f1c8d): from a checker to an eval (DRAFT, in progress)

Goal, in the owner's words: "go through my last sessions and find those that
have used Agent Delegation Kit ... find out what worked well and what worked
poorly. Develop a framework for these retrospectives ... a 'real Eval' of how
the AI is doing, with AI-collected evidence, human overreads, and objective
testing of golden examples."

Decision: extend the existing evals rather than start beside them (D-072,
the owner agreed). The checker, the failure catalog and the D2/D3 design
become the base layer.

Finding from the owner's account: recent catches came mostly from the
dispatching session's own rules (a three-strikes stop-loss, a self-review
that found 3 issues beside a second-model review that found about 10), and
the checker reached the owner about once. Proposal on the table: credit
every catch to whoever made it (checker, dispatcher rule, reviewer, owner,
escaped) and track how catches move earlier and cheaper over time.

Constraint: about 10 minutes of human overread per session, so the retro
must arrive as claims to confirm, proposed rule changes, and a random
spot-check of items marked fine (to measure misses, not only flags).

A read-only transcript study over the 32 sessions that dispatched kit agents
is running. Nothing built yet.

## 2026-11-09, session 6116bb65: where the session registry came from (written 2026-11-17)

Written eight days late, at the close of the session, from its transcript and the files it left. Its main work was
elsewhere (a check for replies that one of the working root's hooks had missed); the registry was planned alongside.

Goal, in the owner's words: "I want you to plan a better way and place to save session IDs. I lose them when something
causes an accidental exit from a Claude session in a terminal window, and then I can't see the 'resume' claude session
ID. I also want a date and time of session start and end-of-session status, so I can look at any open terminal windows
with Claude Code sessions and see how old they are, and relate the transcript to the project status."

The owner amended the first plan the same day: name each session's projects at the top of its transcript; show a
notice for sessions that closed without a clean exit; stop accidental exits ("it's too easy to hit Escape and exit
from Claude Code!"); and make it work the same on any machine, with a look at each machine's sessions over SSH.

What the amendments changed:
- One install for every machine, from this kit, registered at the user level so it runs wherever a session starts.
  Each machine logs only its own sessions, because a session can only be resumed where it ran; `sessions` answers
  locally or over SSH. No merged cross-machine view: the owner asked to look, not to merge.
- The projects go into the session's first line and its name (the documented `sessionTitle`); a hook cannot edit
  the first line of the transcript itself.
- No keybinding can stop an accidental exit (vendor documentation, read 11-09): Ctrl+C and Ctrl+D are reserved and
  already need a second press, and a single Esc is documented never to exit. So the guard became a launcher, `cc`,
  that keeps the window open after any exit and offers resume with one key.
- Exits by key count as unfinished in the notice: the documented end reasons do not separate an accidental exit by
  key from a deliberate one, so a notice that looked only for crashes would miss the most common case.

Finding: Claude Code keeps one small, undocumented file per live process (session ID, folder, start time, busy or
idle). That day it listed 7 open sessions, the oldest open since 10-22. It is used as a secondary source only.

Decisions, owner, 11-09: the registry (ALL-096), the launcher (ALL-102), and the order (ALL-097): decision IDs by
project first, then this registry, then the Mac install. The registry maps folders to projects through the code table
that the decision-ID work added to the working root's register.

Next: session ba39343c built the registry the same evening (next entry). As of 11-17 it is neither installed nor
committed; the folder is untracked here, and the hygiene test flags it (ADK-128).

## 2026-11-09, session ba39343c: session registry (draft)

Goal, from the owner's brief: always know which projects a Claude Code session touches, when it started, whether it
ended cleanly and how to resume it; make an accidental exit cost one key. Same files on every machine, built and
tested on the Windows PC first.

Probes before building: a hook from a settings file runs in a folder with no project settings; a SessionStart
`sessionTitle` sets the session name (custom-title entry in the transcript); `--resume` works from another folder;
`--session-id` exists, so a launcher can choose the ID itself. Refresh timing of the status line and the SessionEnd
reason for a closed window were left for a session with the owner present.

Findings that shaped the design: hooks receive the entry point and an attended flag in their environment, so
scripted `claude -p` runs can be logged but kept out of "unfinished" notices; Claude Code keeps one small file per
live process, a useful secondary source for the open list; an existing status line was already configured, so
replacing it waits for the owner's yes.

Built in `session-registry/`: a log library, one hook script with start/end/touch modes, `sessions`, `cc`, a status
line script and an installer that prints settings lines and never edits them. 28 tests; one caught a real bug (an
empty launch project matched the catch-all row of the project table). A real `claude -p` run against a scratch
install showed the first line, session name, an unfinished notice for a planted session and the project line in the
transcript. An Opus review was in progress when this entry was drafted. Not installed; live exit checks pending.

## 2026-11-10 (bf9f1c8d, continued): the first blind pair is graded

Continues the 2026-11-07 draft entry above. The owner graded all 20 findings of the first blind review pair as real
and split his preference: B (Opus) for internal consistency and more unique findings, A (Fable) for two validity
findings nobody else saw (the scored session picks its own evidence; the retro goes stale when the owner steps away).
He promoted the stale-retro finding to severity 1 and raised the overread budget to 20 minutes (30 for critical
work). He judged the discovery phase too slow and set a target: twice as fast for about 15% more cost, possibly three
Fable runs a week instead of two. A Fable re-think of the prospective layer and an Opus second opinion on the
evidence-selection finding were dispatched. A docs check found that a PreCompact hook can block compaction and that
compaction also fires after about an hour idle, so a mechanical pre-compaction checkpoint is possible. The dispatcher
confessed that it normalized the two finding lists while knowing which model wrote which, an instance of the blinding
leak the reviewers had flagged.

## 2026-11-10 to 11-17 (bf9f1c8d, close): which Fable answers, and a session that ran long

The last stretch of this session settled a routing question the eval plan depends on. The owner wanted the newly
released Fable 5.2 for the prospective-layer re-think. The dispatcher first claimed that `--model fable` did not reach
5.2, because no transcript showed 5.2. The owner pointed out that his own Fable session had sent no message yet, so it
had left no transcript, and its banner read "Fable 5.2". The claim rested on an empty result with no positive control.
It was confessed and logged as a trivial error (ERR3), the first error the owner called rather than the session.
The owner then had the dispatcher launch a dummy Fable task to see which model answered. A subagent asked for "fable"
from an Opus session ran 5.1 (the model field in two transcripts), while a main session started on Fable ran 5.2. The
rule written for later stages was that any stage needing 5.2 tells the owner to start that session on Fable himself.
Two days later, on a newer Claude Code, another session found that both routes reach 5.2 and pinned the alias in user
settings (ADK-171), which retired that rule. The lesson is that a model-routing fact has a version stamp, and the
capture tool must record the model the API reports, not the alias requested (ADK-172).

The owner also confirmed the subscription situation: the higher plan for about one more month, then possibly the base
plan, so designs and quotas are to be planned for the base plan (ALL-129). The edit recording this went into the shared
agent instructions file just before the owner froze that file on this machine until a restructured version arrives
from the reference machine. A wanted change now goes into the register instead.

What did not work: this session was kept open across a week after its formal close on 11-10, long after the
thresholds in the session-hygiene rules. Later work happened in other sessions, which overtook its status notes (the
Fable rule above). Keeping a closed session open for small follow-ups costs context and memory, and its notes
go stale while it sits.

## 2026-11-10 (6ad62f18): revising the eval-system design

Goal, from the session brief: turn the eval-system design draft into the approved design by applying the merged
25-item fix list from the first blind pair, keep the items still awaiting the owner marked open, and give the owner a
printable HTML copy. The owner confirmed the restated task ("all good, proceed").

Before writing, two facts the draft rested on were checked by script against the frozen golden store, because the last
session's confessed error was a scanner claim copied into the design unchecked. All 92 subagent transcripts carry the
model that ran on their assistant records, so the draft's resolution chain for the model was dropped and the ledger
reads the actual model directly. The reviewer finding that called the dispatch counts too low turned out to be counting
Agent calls (107) where the draft counted distinct agent IDs (92: 83 kit, 9 non-kit); the design now names both and
leaves the 15-call gap as an unverified item for the first ledger script.

What changed in the design: records gain machine fields and a per-machine profile row now, so the Mac joins later
without a migration; cost becomes summed usage fields with a price-weighted figure; budgets move to turns; subagents
confess only in their handback and only scripts write the error and findings logs; one Agent hook runs record, gate and
sampler in that order, reconciled with the earlier hook design; the retro is rewritten in place at every decision reply
instead of once at the end; the claims the owner checks are drawn by script, weighted and seeded, with a severity floor
the confessor can raise but not lower; and the prospective layer now learns mainly from replaying past reviews and
scans in a sandbox, graded by git history, with one live blind pair a week as the control. A coverage table maps every
review finding to where it is resolved. Eight choices stay open with recommendations.

Stopped at a stop-loss: the revision is 793 lines against the brief's 700-line limit, so the reviewer pass and the HTML
copy wait for the owner's choice on splitting it into a design and an appendix (ADK-135). Tests: 224 passed, 1 failed,
the same untracked-file hygiene failure as last session (ADK-128), unrelated to this commit.

2026-11-11, same session: the owner chose the split ("135 a, then run the reviewer"). The design keeps its intent,
goals, evidence, architecture, decisions, constraints, gates and risks (650 lines); a companion appendices file takes
the builder's calls, the owner's questions, the open choices, the unused-data list and the coverage table (163 lines).
Section numbers stay as they were, so a reference such as "8a.3" still resolves, and a stub heading in the design points
across. The split moved lines by range rather than rewriting, so no wording changed. One fresh reviewer then checked
every fix item against both files.

The reviewer confirmed all 25 items were covered (23 applied, two open with their rows) and that the coverage table
pointed to the right places, then found eight new contradictions the revision had introduced. The worst: the severity
floor ("anything caught by the owner is at least 2") would have silently raised every owner-called ERR3 to 2, so the
owner's own trivial-error label could never stick. Fixed so an explicit owner level wins. The others: a hook's own
fault had no source value in the error log; the hooks' state folder read as a second record store, now named working
state with the transcript authoritative; sampler stickiness lived per session, so a brief resent in a new session
could be sampled again; a tool-call budget above the turns cap was a WARN in one place and a FAIL in another, now a
FAIL (the answer golden case G-01 expects; a designer's call the owner may override); the gate-1 probe list missed two
probes named elsewhere; one volume figure was stale; and three cross-references broke in the split. Two of the
reviewer's quotes did not appear in the files; its findings were checked by grep before any fix. A printable HTML copy
of both files now exists for the owner.

Later on 2026-11-11 the owner overrode that budget call ("warn"): a tool-call figure above the turns cap only warns
and asks for turns, since one turn can hold several calls; only a budget stated in turns above the cap is refused.
G-01's expected answer became WARN.

The owner then settled the size stop-loss (ADK-136 a): the brief template now asks an agent to project the final size
before starting, to check at the limit and continue only within 10% of it, and to stop at 125% however close to done,
with a purely mechanical remedy such as moving whole sections allowed without waiting. The analysis behind it: nothing
was lost by checking late, since the split was a move of whole sections, but the overrun was predictable from the start
(463 lines plus 25 items at about 13 lines each). The owner also chose to rename one earlier example project to a
neutral stand-in, history included; that work is briefed for its own session.

## 2026-11-11 (c4554faf): an example project renamed, and the eval work becomes the top goal

At the owner's request, the private project the kit was first used on is being renamed to a neutral stand-in, a
private device-monitoring project, at the tip and through the whole history; the lessons about delegation stay word
for word. Step one, a read-only map of every file, patch and commit message, is done; the edits, the history rewrite
and the push are still to come. The map found one tell the brief's term list had missed, so the list grew by a word.

The owner then asked whether the clean-up was feeding the eval work. It was not, and the miss was close to costly:
the session had recommended deleting a stale agent branch without reading it, and the branch held the checker's
brief parsing and budget warning, which the eval design says to merge. Nothing was deleted. The owner called it a
severity-1 error and asked for a standing change: before and during any task, ask what it can feed elsewhere and
propose that unprompted. Two proposals are open: a short goals file read at session start with a "Feeds" line in
task framing, and a mechanical look-before-delete guard. His decisions for the scrub: keep the branch and rewrite
it too; record a map from old commit IDs to new ones and keep the pre-rewrite copy locally, because the replay plan
and grading by git history both use the old IDs; run two model pairs inside the scrub where a script knows the
right answer (a scan pair and a review pair); and add record conventions to the brief template (a job class line,
a pair line, a budget in turns, an "Errors I made" section) so every dispatch from now on is usable as eval data.

The owner also set the eval trials as the top goal for about eight days, outranking other work three to one:
30 to 200 blind dual-agent samples with his judging, a pre-registered measurement plan, short public posts along
the way and an article at the end. Pushback he accepted: at that sample size the honest claim is the harness, the
protocol and early estimates with intervals, not a verdict on which model is better (by the session's rough
arithmetic, about 100 pairs detect a 15-point difference); his judging hours, not tokens, limit the sample, so
pairs graded by script and replays graded by git history carry most of it, and the replay engine moves from last
to second. Decided: pair every script-gradable dispatch and about 40% of judged ones, 1 to 1.5 hours of judging a
day, a literature check before the first post, severity anchors plus a re-rate for his own consistency. A Fable 5.2
session writes the pre-registration from a brief written here. Judges from another model family are still open:
the session's lean is Claude-family judging for portability plus a small cross-family panel that measures how much
Claude favours Claude, which a single-family design cannot measure.

## 2026-11-11 (a710c44f): the measurement plan is fixed before the data

The owner's goal for this session, from the brief the previous session wrote: "Fix, before the data comes in,
exactly what the kit eval sprint measures, how it is judged, how it is analysed and what it may claim." The
result is `evals/PREREGISTRATION.md`, a dated pre-registration written by a Fable 5.2 main session.

What it fixes: two primary questions (the paired difference in acceptance, and cost per accepted output as a
ratio of sums), two model comparisons and four job classes named in advance, a pairing rule driven by the brief's
hash so the dispatcher cannot pick favourable cases, what counts as an exclusion (a cap hit does not), one
results table shell, clustered and bootstrapped intervals on paired differences, a fixed day-8 report with no
significance wording, and a deviations log. Pilot pairs, including the review of the document itself, enter no
estimate.

Findings that shaped it. The earlier rough power figures held up as a normal approximation, but the exact test
is weaker: at 30% disagreeing pairs, 100 pairs give 0.75 power for a 15-point difference, and 30 pairs can only
see a difference near 30 points. So the first report is an estimate with a wide interval and the document says
so. The routing rule "six clean replays" bounds a miss rate only below 39%. A literature check by a research
subagent confirmed the statistics paper the owner was pointed to and placed its "969 questions" figure as an
illustrative example; one of three recent judge-bias papers had been withdrawn and is not cited; and cost per
successful output is already a published metric, so the novelty claim was narrowed to the combination and to
"we found no prior study", never "nobody has".

On judges from another model family, the recommendation (the owner decides): no AI judge sets a primary outcome,
which is what makes the design portable to a single vendor; and because both arms of every comparison come from
one family, another family does not separate them. The rule that matters is that a judge is never an arm's own
model. A three-judge panel is a secondary instrument to run after day 8 on stored blind pairs, since judging can
be replayed and collection cannot.

Left open for the owner: the rule for an "accepted" review, whether supervision cost is folded into the cost
figure, the size of his own consistency check, the trigger for the second publish, and a public timestamp for the
registration while the repository cannot be pushed. The draft was sent to two reviewer models under one brief,
with a script holding the labels, as the second blind pair for the owner to judge.

That review changed the plan more than the literature did. Each reviewer wrote to a file under a random name and
handed back only the name; a script read the model from each transcript, assigned the labels and kept the
mapping, so the session fixed the draft without knowing who said what. Both reviewers found, independently, that
a replay as the design describes it is not a pair: only the challenger is re-run, and later history confirms the
original's findings because they were acted on. The plan now counts a replay only when both models run fresh on
the past task, and puts challenger-against-original comparisons in a table of their own; that narrows the
design's replay engine and is the owner's call. Other fixes from the review: an empty review no longer passes
the acceptance rule; every brief's hash and tags are logged before the pairing draw, so rewording a brief cannot
re-roll it; rework cost left the primary cost figure, because only the output that was used ever gets reworked;
the confirmatory family and its correction are listed exactly; the exact interval replaces the bootstrap at
small counts; the owner sees no per-model estimates between publishes, since he is also the judge; and the
second publish is set by date alone. Not fixed, and said so in the document: the registration still has no
public timestamp, and seven register rows are open inside it.

Continued 2026-11-12, same session. The owner answered six of the open rows: the review acceptance rule,
separate supervision columns, the date-only second publish and the both-fresh replay rule stand as
registered; the consistency re-rate grows to 20 rows; the public proof is an OpenTimestamps stamp, and
version 1.0 was stamped that day. He also relayed an outside question: an agent can confess trivial errors
to look honest. He asked what else would make the plan hold up, and allowed a third independent review.
The registered pairing draw was applied to that review's brief and came out unpaired (76 against a
threshold of 40), so one reviewer ran. Its ten findings, all taken: live pairs unblind themselves once
the used output is acted on; the first fix for confession gaming had its severity threshold inverted;
errors that need use to surface exist only for the used arm, so they cannot be a paired difference; the
dispatcher writing every brief is of the family under test; nothing recorded why a task existed, so tasks
could be made to feed the study; an outsider could check the plan's date but not the data; the cost ratio
had no interval defined for small counts. Version 1.1 records these as ten entries in the deviations log,
written before any confirmatory pair. Left for the owner: same-model control pairs as a noise floor, which
marks the re-rate covers, and whether the newest model version joins as a confirmatory arm. An error of
the session's own: the reviewer was told the owner's two pairs per overread were his whole capacity, when
he had offered them on top of the blind-grading time; the log entry states it correctly.

Later on 2026-11-12, same session: version 1.2. The owner chose same-model control pairs (four in the
first week), committed to asking one other person to rate a subsample (he puts the chance at one in
four, and not before day 10), and ruled that the newest Fable version replaces the older one wherever
Fable is used, five uses in the week. Three more deviations-log rows record this; no confirmatory pair
existed. A transcript check showed that subagents inherit the newest version from a main session started
on it. The owner also asked how to learn from errors that only surface through use, which the plan had
just removed from the paired comparison: could the alternative model have avoided them? The proposal
keeps them out of the comparison (they are selected because one model failed) and instead replays the
frozen brief three ways, same model, other model, same model with the fix, to sort the cause into model,
brief or chance. It is a register row, not built.

## 2026-11-12 (ac0e471e): the Fable shortcut is pinned, and checked from every kind of session

The owner asked for "a simple test that launches Fable and determine which Fable version is launched:
5.1 or 5.2". Two days earlier a subagent asked for "fable" from an Opus session had run the older
version. The check read the model the API reported, never the model's own answer: the usage block of a
headless run and the model field of each subagent transcript row. Every route now ran the newer version:
a main session started on the shortcut, a subagent from an Opus session, and later one from a Sonnet
session. The owner approved pinning the shortcut in the user settings anyway, as insurance against the
shortcut moving again. A plain "it still says 5.2" would not have shown the pin works, since 5.2 was
already the default, so the test pointed the setting at the older version for one run and saw the model
follow; a shell variable could not override it. The owner also approved recording the reported model next
to the requested one on every eval run, since the same request had given two different models in two
days. That belongs in the capture tool, which does not exist yet.

## 2026-11-13, session 79d5edad (from another project): a reviewer outside the repository

A session in another project dispatched `reviewer` for a narrative review of an evolution log before that repository went public. The review was good: it found a heading-and-date mix, a stale runbook header and undefined terms that the writing session had passed over. But the agent started in the working root, which is not a git repository, and reported that it could not tell tracked files from ignored ones. The owner chose to fold the lesson into the kit (ADK-177): the brief template's Context now says to name the repository's absolute path and run git from there, failures.md gains F13, and the brief is kept, generalized, as `examples/reviewer-brief-narrative-review.md`. Committed, not pushed.

## 2026-11-17/18 (5525030d): the pilot pair table, and what running it taught

**Goal, in the owner's words via the other machine's brief:** "we want to write up the methodology and show a pilot project", with a results table whose headers were fixed "before you run anything". Sonnet 5.5 against Opus 5.5 on script-graded tasks, all pilot data, one machine, due the next afternoon.

**Questions put and answered before the first run:** the headless arms load no user or project settings, so the owner's interactive hooks do not add turns to the measurement (ADK-264 a); arms get Read, Edit, Write, Glob, Grep and Bash, with web tools and subagents denied (ADK-265 a); a 60-turn cap (ADK-266 a). The session-registry install was held until after the batch so the harness would not change mid-pilot.

**What was built:** `evals/pilot/run_pilot.py`, a plain script the batch runs under, so it does not depend on an interactive session. Pair by pair, with the arm order drawn and logged before the first arm, one appended result line per arm, grading by the task's done-when command plus an allowed-paths check, and a table renderer. 49 tests, each new safety test shown to fail against a broken copy.

**Findings that changed the design, in the order they surfaced:**
- Briefs tell the arm to create branches, and a git worktree shares branches with its source repository; arms run in private clones with no remote instead.
- Arms are not sandboxed, so a guard stops the batch if a source repository's HEAD, branches or status change. It fired once, falsely, on the dispatcher's own commit during a run.
- A run killed at the time limit leaves no result JSON; turns, tokens and the reported model come from the session transcript for every arm.
- The usage window could have ended the batch silently; a limit-stopped arm now waits and runs again (ADK-278 a).
- Selection took all 9 qualifying past dispatches, but 4 already pass their checker before any change (ADK-267 a: keep them, report the rest separately).
- The batch, launched from PowerShell, graded with no tail, sed or grep on PATH, so a real fix scored as a fail. Fixed, with a preflight that refuses such a shell, and the affected runs regraded from their saved diffs rather than rerun.
- The first grading rule let a run killed at the time limit pass. The brief says such a run is "not passed"; the other machine's review caught it, not the tests. Fixed. Thinking it through exposed that no brief states the 20-minute limit, and one says "about 90 minutes", so the pass rate partly measures speed under an untold deadline. The owner chose to keep the rule and report it as a learning (ADK-281 a).

**New work alongside the replays (ADK-279 a):** two test-first tasks, whose briefs and failing acceptance tests were written by a Fable 5.2 agent, a model that is neither arm, after the owner asked how to keep the dispatcher's model out of what an arm is graded on. 3 of 48 open items qualified under a written rule; 2 were taken.

**Presentation:** the other machine proposed one row per model with medians and ranges, and Boardy added: lead with the tasks not already passing, show the per-task grid, and give the overread's direction. Both layouts render from one results file; which goes out is ADK-282.

**Outcome:** 22 runs, none lost. The tables, 3 blind overread packets with a marks sheet, a methods facts sheet and a list of 17 learnings for the next phase went to the other machine. Nothing pushed.

## 2026-11-18 (35ce9583): the pre-registration and its proofs go public on their own branch

**Goal, from the other machine's note, confirmed by the owner:** "publish the three pre-registration versions and their OpenTimestamps proofs on one new branch, so the owner's post can link them." The standing hold on pushing was lifted "for exactly one commit on one new branch".

**Why a separate branch:** the write-up says the pre-registration was timestamped before any confirmatory pair. A reader can check that only if the files and proofs are public. `main` still waits for the history rewrite, so the files went out on `prereg-public`, cut from the public `main`, with nothing else on it.

**Questions and answers:** the session restated the note and listed what did not line up (the hold was lifted only through the note; the proofs sat outside the repository, so a folder had to be chosen). The owner confirmed the task and the exception. The folder `evals/prereg/` was the session's choice.

**Findings:**
- The proofs had been pending since 2026-11-12. All three upgraded and verified: Bitcoin block 975620, attested 2026-11-12. The three versions were stamped hours apart and still share a block, because a calendar server folds pending commitments into one transaction.
- Verification ran in lite-client mode: block headers from public explorers, no local node. The README says so.
- The repository checks text out with LF everywhere, so a clone gives the stamped bytes and no extra attributes file was needed. The file fetched back from the public branch has the stamped hash.

**Built and verified:** one commit, seven files: three versions, three proofs, a README with each SHA-256 and the verify commands. Leak scan clean on all of them before the commit and again in the pre-push hook. 225 tests pass. The diff against the public `main` lists only those seven files.

**Left out:** `main` and its held commits, pilot data, task lists, results, and any post. No pre-registration file was edited.

**Addendum, same session:** the owner asked what could be done about the caveats. Two closed with one command each. The block's header time, read from a public explorer, is 2026-11-13 02:26:51 UTC, a different calendar date from the US Eastern one the client prints. The local commit times were read from git, and the file at each commit hashes to the stamped version; they stay the owner's record, since those commits are not public. The third caveat cannot be closed: three versions in one block have no order in the proofs, and the claim that matters needs only that the last version precedes the first confirmatory pair. The owner approved a second commit on the branch, README only, to state the UTC time and the block hash. Lesson: a timestamp without its zone is a claim a reader in another zone will find false.

**Close of session:** the owner opened pull request 1 from the branch by hand and left it open, so the public record of the publication carries his own action and a time from the host, made before any post. It stays unmerged while `main` waits for the history rewrite. The other machine received four notes: the publication report, the list of held commits with the block time, the README change, and the pull request. The owner edits and posts the write-ups himself on the other machine, where his writing samples are; this session drafted no post text.

**After the close, same session:** the owner approved a rule: every date or time states its zone, UTC first, and a claim of "before" names both times. It went into the brief template. The claim behind the publication was then checked against this machine's run records: no confirmatory pair has run here. The pairs so far are the two pilot pairs the pre-registration already discloses, one unpaired pilot review, and the pilot batch, whose first run started 2026-11-18 02:50:53 UTC, five days after the attesting block (2026-11-13 02:26:51 UTC). Whether the other machine ran any pair was not checked from here.

**Last step of the session:** asked what data in hand nothing used, the session listed nine items; the one that mattered was that the pilot's blind overread had not been marked, and that nothing recorded the state of the blind files before marking, although the pre-registration promises exactly that for confirmatory pairs. The owner chose to hash and timestamp first and mark later. A log of the hashes of the three overread packets, the two outputs of the second pilot pair, both label mappings (hashed unopened) and both blank marks sheets was written at 2026-11-19 03:16 UTC and timestamped. The blind files went to the other machine for marking; the mappings stayed behind. If the marks are not done before the posts, the posts say the pilot was graded by script only.

**Resumed an hour later:** the other machine relayed the owner's request for a record of the attesting block, to cite in the posts, and his understanding that a single block holds all the timestamps. The record showed that is not exact: each proof holds four attestations, from four calendar servers, in three blocks, and the pattern is the same for all three versions. What is true, and what the record says, is that every version is attested by block 975620. The block data was read from two public explorers, which agree, and the parent block turned out to carry a later header time than its child, so the record tells readers not to quote the time to the second. With the owner's word, a third commit put the record and the raw client output on the public branch; the open pull request picked it up. Pushback: the session recommended a fresh session for this because of its own length; the owner chose to finish here.

## 2026-12-05, session 10d9b3b8 (PC, Opus 5.5): no session links in cloud-session commits

**Goal, in the owner's words:** "We need to turn off those commit links for cloud sessions. ... I actually need that to be applied to all my repos."

**Finding that shaped it:** a subagent read the Claude Code docs. Cloud sessions read only the repository's committed `.claude/settings.json`, not the user's own settings, and there is no account-wide switch. Sessions spanning several repositories ignore that file. The other machine had said the setting goes in two places; its note named one, so the question went back to it rather than being guessed.

**Built:** one commit adding `.claude/settings.json` with `attribution.sessionUrl` false. Suite unchanged (one known failure on an untracked folder).

**Held:** not pushed. The owner's word: no push of this repository until the planned history clean-up is done.

## 2026-12-12, session c87e2ecd (PC, Fable 5.2): a private project gets a neutral name, and the proofs are checked first

**Goal, in the owner's words:** "carefully sanitize ... The MANDATORY priority in ANYTHING touching that whole repo is to preserve the timestamped proof."

**Asked and answered:** how wide (the owner: every file, both file names, the commit messages); in what order (the owner: evidence first, then the files as they stand today, then history only at a separate word); whether anything already published limits the work (the owner: no).

**Finding that shaped it:** the proofs attest file bytes, not commits, so they survive any change that leaves the pre-registration files alone. What a history change would cost is the host's own record of when those files were published. So the first step was to copy that record and the nine files aside, and to run the client on all three proofs again: each still returns block 975620.

**Second finding:** the host's folder and file pages carry the repository's whole top-level file list, so saving them to a public web archive would have fixed an old file name there for good. The session had told the owner the opposite and corrected it before anything was sent. Only the raw files, the pull request page and two API pages were put forward for archiving.

**Built:** one commit. The private project that gave the kit its first real run is now "the monitoring project" throughout, its example brief and field notes are renamed, and three links follow. The lessons are word for word; names, paths and one argument name are stand-ins, and the example brief says so. The check for the old names lives outside this repository, because a list of them in a public test would defeat the purpose. It was shown failing on a copy with one name planted.

**Left out:** history, and any push. `evals/prereg/` was not touched.

**Next morning, same session:** the owner asked that the example brief's code names and quoted log lines become stand-ins too, since the real ones could be searched for. A second commit does that; the brief's header says so. The public web archive still refused the session's requests, so saving the twelve pages stays with the owner.

**That evening:** the archive answered again once the owner found the cause on his side. The session saved thirteen pages there and read each one back: the pull request page, the host's own record of it, the event feed with the branch-create and push times, a listing of the pre-registration folder, and the nine files, each of which hashes the same as the copy set aside. The archive refused the raw-file addresses, so the host's API form of the same files was used. The owner asked for a second, independent archive and saved four pages there by hand; one address failed because that archive drops the query part, and a tree address replaced it. A hash manifest of all the evidence was stamped with OpenTimestamps. He then decided the history step goes to a fresh session, on a scratch copy first.

## 2026-12-13, session 640edb4f (PC, Fable 5.2): a kept branch turns out to hold unmerged work

**Goal, in the owner's words:** "explain the implications of keeping the stale worktree branch ... I may have been thinking like a hoarder when I said Keep. pro/con/indifferent, please?"

**Finding that shaped it:** the session read the register row as saying the branch's two commits had been merged (a misreading, corrected below). Git showed they are not on main: neither is an ancestor of it, and 41 of the 43 files they touch are absent from it. The branch is local and was never pushed, so the public repository is the same whichever way the choice goes. The session read this from git before answering; the register row alone would have made "delete" look free.

**Proposal:** keep the branch and carry it through the history step with the others, then decide merge or drop as an eval question afterwards. Alternatives put to the owner: merge it into main first (settles it, but lands ten-week-old eval code just before a public push), or delete it (the work would survive only in the pre-change backup).

**Correction, and the decision:** the owner asked why the branch existed at all. Reading the design answered it and corrected the session: the register's "merged in eval gate 2 as designed" was a plan, not a past event, and the current eval design names this branch as work to merge after a rebase and a fresh suite run. It holds the brief parser and the per-round budget warning, which exists because an agent cannot count its own calls, so an overrun is a finding about the brief. The owner: "I remember this now, the reasons for the work, and they remain valid ... keep it and rewrite it with main. We want to implement this."

**Also found:** a second local branch with one commit not on main, which the hand-over notes for the history step had not listed. The history step therefore covers four branches, two of them local only and not to be published.

**Built:** no code. This entry, committed at the owner's word and not pushed, and a local page showing the branch's commits and diff for the owner to read. The suite was run before the commit: all passed except the one known case of an untracked file.

**Left out:** the history step itself, which waits for a fresh session as already decided, and the merge of the kept branch, which waits for its eval gate.

**Slip on record:** the session told the owner it had removed the word "draft" from this entry's heading when the edit had not matched; the heading went into the first commit unchanged and was fixed in a second one. The claim was made from the command, not from the result.

## 2026-12-13, session 63b28325 (PC, Fable 5.2): the history step is prepared, and stopped by the owner

**Goal, in the owner's words:** "Read this and do the things. You have 15 min to ask me any questions, then I'll go to bed and you can continue."

**What the session took that to mean:** complete the pending timestamp proofs, then run the history step on a scratch clone overnight and stop before the real repository, as the hand-over notes planned. It restated goal, constraints and done-when, and put four questions with a default for each if unanswered.

**What happened instead:** the owner stopped the first rewrite command. One sentence in the session's report, that a stop condition "will not fire" because no instruction file had "a term hit", read to him as if the list of terms to remove might be missing. It was not: the list is kept outside the repository and had been read and used. He also said the four questions were not clear enough to answer, and that this step is too important to run while he sleeps: "we must get it right." The step now happens with him present.

**Finding:** a check the session reported in its own shorthand cost the owner's confidence at the worst moment. A report to someone about to leave must name the thing it refers to in full, and a question meant to be answered in fifteen minutes must say what is being chosen, why it is a choice at all, and what each answer leads to. The session's defaults ("taken as the recommendation if unanswered") were also a way of proceeding on a critical step without an answer; the owner's stop was the right correction.

**Verified before the stop:** no version of the instruction files in history contains a term (with a control that the search could match); the main branch's tip is clean and the three other branch tips are not, which settles an open point about the fourth branch; three commit messages need rewording; the three pending proofs were completed and verified on copies.

**Built:** a scratch clone with the four branches and no remote, and two filter scripts. No branch was rewritten anywhere.

**Correction the next morning:** the session had told the owner the stopped command never ran, on the strength of the refusal message. The disk said otherwise: the command had started, and on a throwaway copy of the scratch clone it had processed 23 of 78 commits before it was cut off. No branch had moved and the real repository was not involved, but the claim was made from the message, not from the result, the same slip the previous session recorded. A refused or interrupted command may have partly run; read the disk before reporting.

**Dry run, read-only, the next morning:** a script computed in memory what the rewrite would produce for every commit, without rewriting anything. It answered three of the owner's questions with facts instead of guesses: which wordings the replacement table still misses (two identifiers and two unit abbreviations, in old versions only), that every commit gets a new identifier, and that no commit comes out empty, which removed the premise of one of the open choices. The owner settled five choices that morning from the reworded rows.

**Left open, logged for the owner:** who writes replacement wording for old phrasings the table misses; how the three messages get their new text; where the report of the result lives; how the real repository takes the result; and three smaller points found while preparing (proof originals still marked pending, commit identifiers quoted in files that will no longer resolve, and two commits whose diffs may shrink to nothing).

**Decided by the owner the next morning,** from the reworded choices: the session proposes each new replacement wording and he approves it before a rerun; the same table runs over the commit messages and he edits what reads badly; the report of the result stays a local page; the real repository gets the identical rewrite, proven equal to the rehearsal, after a fresh backup; quoted commit identifiers are corrected at the tip by one ordinary commit after publishing, not inside history, because a rewrite that changes only what it names is easier to check; the two clean-up commits stay and get titles that say what they now do. He also closed the oldest open eval question, after reading a page that showed the planned task bank had been a design and never a list, and added a requirement: track, month by month, how many jobs of each of the six kinds the eval mechanism has actually checked.

**Committed at the owner's word,** not pushed. The entry was held as a draft overnight because he had asked that nothing more be done to the repository; the rehearsal clone is remade afterwards so it holds this commit too.

## 2026-12-16, session 63b28325 (PC, Fable 5.2): the history is rewritten and published

**Goal, in the owner's words:** "This is a critical step and we must get it right."

**What changed:** the private project behind the kit's first real run is a neutral stand-in in every version of every file and in every commit message, not only in the newest ones. This was done at the owner's request. The published history was replaced on 2026-12-16. **Commit IDs quoted before that date, in older versions of these files or anywhere else, are old ones;** the two still quoted in today's files are corrected in the commit that adds this entry.

**What did not change:** the pre-registration files are the same bytes, so their timestamp proofs still verify. Every commit keeps its author and its dates. The newest version of every file was the same before and after.

**How it was checked:** a script paired all 79 local commits, old with new, and confirmed that each file and message is exactly what the approved replacement table gives. The search for leftovers was also run on the old history, where it had to find something, and did. The rewrite was rehearsed on copies until it passed, and the real run gave the same commit IDs as the rehearsal. After publishing, a fresh clone made without signing in was searched again and the suite was run on it: 225 passed.

**Decided by the owner on the way:** five replacement wordings, shown old against new; new messages for two commits whose old ones no longer matched their changes; and a separate yes for the rehearsal, for the real repository, and for publishing, which he ran himself.

**What went wrong:** the first attempt to publish was refused, because the host has its own rule against overwriting the main branch. The session had checked its local guards and not the host's. Both branches were sent as one all-or-nothing push, so nothing was left half done. The owner switched the rule off, pushed, and switched it back on; the session confirmed it is active. Lesson: before handing someone a command for a remote system, read that system's own rules.

**Also here:** the eval design now names the 11 pilot tasks as the quick test for a new model, as the owner decided on 2026-12-14.

**Left out:** tracking how many jobs of each of the six kinds have been checked, month by month. That gets its own planning session.
