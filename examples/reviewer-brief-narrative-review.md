# Example: reviewer brief for a narrative review

A read-only review of a project's construction-and-evolution log before the
repository went public, 2026-11-07. It went to the `reviewer` agent, ran in
the background in 8 tool calls, and returned a report of about 900 words.
The report found what the session that wrote the log had missed: headings
and dates out of step, a stale header in the runbook, machine names and
project terms used before they were defined, and changes the log never
recorded. The one gap (failure F13): the brief did not say to run git from
the repository, so the agent could not separate tracked from ignored files.
That line is added below in brackets.

Project details are generalized. Why it works: it says what a newcomer
lacks, gives a numbered list of what to report, and caps the length.

---

Read-only review. Repo: `<absolute path to the repository>` (about to go from
private to public). Do not edit anything. [Run git commands from that path;
the session's own folder is not a repository.]

Goal: judge whether a newcomer can read the project's story start to finish
and understand it as one coherent narrative, and list concrete fixes.

Read in full: `<project>-EVOLUTION.md` (one entry per session, newest at the
bottom; this is the main target). Skim for consistency: `README.md`, the
as-built runbook, and the project's `AGENTS.md` (its section on the logs
defines what an entry must hold). Style references: the LLM-tics list and the
house documentation style.

Background a newcomer lacks: `<three to five lines: what the system is, the
machines involved, the outside parties>`. Repo wording rules: `<for example,
the person is always "the owner">`.

Report, as a numbered list with line numbers:

1. Narrative breaks: entries that read like a pasted snippet or a status dump
   rather than part of a story; abrupt jumps; missing transitions; events
   mentioned before they are introduced; terms or names used before they are
   defined.
2. Gaps and contradictions: periods or events missing (name the latest work
   you expect to find); facts that disagree between the log and the READMEs
   (versions, dates, counts).
3. Style: machine-written tics, status-log shorthand, tense drift, overlong
   entries, jargon a newcomer cannot parse, wording that would embarrass in
   public.
4. Structure recommendation: should it gain a short opening overview, and
   headings by phase as well as by session? Propose an outline that keeps
   the per-session entries.
5. Anything private or sensitive for a public repository: quote the line.

Keep the report under 900 words. Quote at most a short phrase per finding.
Budget: about 25 tool calls; if a file cannot be read twice, say so and go on.
