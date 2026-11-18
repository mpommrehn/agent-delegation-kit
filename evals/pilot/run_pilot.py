#!/usr/bin/env python3
"""Pilot pair runner: the same task, two models, graded by script.

Subcommands:
  run      run both arms of every task, pair by pair, appending one JSON line per arm
  table    render the pilot results table from the results file
  packets  write blind overread packets for N complete pairs (labels A/B by script)

Every path comes from an argument; nothing here names a machine or a person.
Python standard library only.
"""

import argparse
import datetime
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time

ARMS = ("sonnet", "opus")
MAX_TURNS = 60                     # ADK-266 a
WALL_LIMIT_S = 1200                # 20 minutes per run
ALLOWED_TOOLS = "Read,Edit,Write,Glob,Grep,Bash"        # ADK-265 a
DISALLOWED_TOOLS = "WebFetch,WebSearch,Agent"
INSTRUCTION_FILES = ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md")
# Untracked build litter that is never counted as a touched path.
IGNORED_PARTS = ("__pycache__/", ".pytest_cache/", ".mypy_cache/")
IGNORED_SUFFIXES = (".pyc",)
LIMIT_PATTERNS = re.compile(r"usage limit|rate limit|limit reached|overloaded|quota", re.I)

TABLE_HEADERS = ("Tasks (n), repos", "Pass rate, per arm", "Cost per task, per arm",
                 "Turns, per arm", "Wall time, per arm", "Overread added")
OVERREAD_CELL = "owner, after 2026-11-18 16:00"


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


# ---------------------------------------------------------------- scratch check

def instruction_file_above(path):
    """Return the first CLAUDE.md/AGENTS.md found in path or any parent, else None."""
    p = os.path.abspath(path)
    while True:
        for name in INSTRUCTION_FILES:
            cand = os.path.join(p, name)
            if os.path.isfile(cand):
                return cand
        parent = os.path.dirname(p)
        if parent == p:
            return None
        p = parent


# ---------------------------------------------------------------- grading

def ignored(path):
    p = path.replace("\\", "/")
    return any(part in p for part in IGNORED_PARTS) or p.endswith(IGNORED_SUFFIXES)


def inside_allowed(paths, allowed_prefixes):
    for p in paths:
        q = p.replace("\\", "/")
        if not any(q == a.rstrip("/") or q.startswith(a.rstrip("/") + "/")
                   for a in allowed_prefixes):
            return False
    return True


def grade(done_exit, touched, allowed_prefixes, test_files_unchanged):
    """Pass = done-when exits 0, every touched path is allowed, test files untouched."""
    return (done_exit == 0 and inside_allowed(touched, allowed_prefixes)
            and bool(test_files_unchanged))


def classify(result_json, returncode, timed_out, worktree_changed, stderr_text=""):
    """Return (status, cut_off, reason).

    status "completed": the model ran; it counts, pass or fail.
    status "not_run": a usage limit or an environment failure stopped it before it
    did any work; it is never a fail and the pair is listed as incomplete.
    """
    if timed_out:
        return "completed", True, "wall-clock limit"
    if result_json is None:
        if worktree_changed:
            return "completed", False, "no JSON output, but the worktree changed"
        return "not_run", False, "no JSON output: " + (stderr_text or "").strip()[:200]
    subtype = result_json.get("subtype", "")
    if subtype == "error_max_turns":
        return "completed", True, "turn cap"
    text = str(result_json.get("result", "")) + " " + (stderr_text or "")
    api_err = result_json.get("api_error_status")
    if result_json.get("is_error") and (LIMIT_PATTERNS.search(text) or api_err in (429, 529)):
        return "not_run", False, "usage or rate limit: " + text.strip()[:200]
    turns = result_json.get("num_turns") or 0
    if result_json.get("is_error") and turns <= 1 and not worktree_changed:
        return "not_run", False, "error before first tool call: " + text.strip()[:200]
    if result_json.get("is_error"):
        return "completed", False, "error after work began: " + subtype
    return "completed", False, ""


def usage_summary(result_json):
    mu = (result_json or {}).get("modelUsage") or {}
    tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    for v in mu.values():
        tok["input"] += v.get("inputTokens", 0)
        tok["output"] += v.get("outputTokens", 0)
        tok["cache_read"] += v.get("cacheReadInputTokens", 0)
        tok["cache_write"] += v.get("cacheCreationInputTokens", 0)
    models = sorted(mu)
    main = max(mu, key=lambda k: mu[k].get("outputTokens", 0)) if mu else None
    return models, main, tok


def transcript_dir(worktree, home=None):
    """Claude Code keeps a session's transcript under ~/.claude/projects/<cwd, every
    non-alphanumeric character replaced by '-'>. It survives a run killed at the wall limit."""
    name = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(worktree))
    return os.path.join(home or os.path.expanduser("~"), ".claude", "projects", name)


def transcript_usage(worktree, since, home=None):
    """Tokens, model and API calls from the transcripts written since `since` (epoch s).
    Streaming writes one line per content block, so assistant lines are deduplicated by
    message id. Returns None when there is no transcript."""
    d = transcript_dir(worktree, home)
    if not os.path.isdir(d):
        return None
    msgs = {}
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        if not fn.endswith(".jsonl") or os.path.getmtime(p) < since:
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                m = e.get("message") or {}
                if e.get("type") == "assistant" and m.get("id") and m.get("usage"):
                    msgs[m["id"]] = (m.get("model") or "?", m["usage"])
    if not msgs:
        return None
    tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    out_by_model = {}
    for model, u in msgs.values():
        tok["input"] += u.get("input_tokens", 0)
        tok["output"] += u.get("output_tokens", 0)
        tok["cache_read"] += u.get("cache_read_input_tokens", 0)
        tok["cache_write"] += u.get("cache_creation_input_tokens", 0)
        out_by_model[model] = out_by_model.get(model, 0) + u.get("output_tokens", 0)
    return {"api_calls": len(msgs), "tokens": tok, "models": sorted(out_by_model),
            "main": max(out_by_model, key=out_by_model.get)}


# ---------------------------------------------------------------- git helpers

def git(args, cwd, check=True):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r


def repo_state(repo):
    """What an arm must never change in the source repository: its HEAD, its refs and
    its main working tree. Arms run in a detached worktree, but Bash is not confined."""
    return (git(["rev-parse", "HEAD"], repo).stdout,
            git(["for-each-ref", "--format=%(refname) %(objectname)"], repo).stdout,
            git(["status", "--porcelain", "--untracked-files=all"], repo).stdout)


def make_checkout(repo, start_commit, dest):
    """A private local clone at the start commit, with no remote. A worktree would share
    refs with the source repository, so a branch an arm creates would land there; in a
    clone it stays in scratch, and nothing can be pushed back."""
    parent = os.path.dirname(dest)
    os.makedirs(parent, exist_ok=True)
    git(["clone", "-q", "--no-checkout", os.path.abspath(repo), dest], parent)
    git(["remote", "remove", "origin"], dest)
    git(["checkout", "-q", "--detach", start_commit], dest)


def remove_checkout(dest):
    def onerror(func, path, _exc):
        os.chmod(path, 0o700)          # git marks pack files read-only on Windows
        func(path)
    shutil.rmtree(dest, onerror=onerror)


def copy_test_files(repo, target_commit, test_files, worktree):
    for tf in test_files:
        blob = subprocess.run(["git", "show", "%s:%s" % (target_commit, tf)], cwd=repo,
                              capture_output=True, check=True).stdout
        dest = os.path.join(worktree, tf)
        os.makedirs(os.path.dirname(dest) or worktree, exist_ok=True)
        with open(dest, "wb") as f:
            f.write(blob)


def file_hashes(worktree, files):
    out = {}
    for tf in files:
        p = os.path.join(worktree, tf)
        out[tf] = sha256_file(p) if os.path.isfile(p) else None
    return out


def changes_since(worktree, start_commit):
    """Stage everything (commits by the arm included) and diff against the start commit."""
    git(["add", "-A"], worktree)
    names = git(["diff", "--cached", "--name-only", start_commit], worktree).stdout.split("\n")
    diff = git(["diff", "--cached", "--binary", start_commit], worktree).stdout
    return [n for n in names if n and not ignored(n)], diff


# ---------------------------------------------------------------- process helpers

def kill_tree(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, 9)
        except Exception:
            proc.kill()


def run_with_limit(cmd, cwd, stdin_text, limit_s, env=None):
    kwargs = {}
    if os.name != "nt":
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env, **kwargs)
    try:
        out, err = proc.communicate(stdin_text.encode("utf-8"), timeout=limit_s)
        return proc.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), False
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        try:
            out, err = proc.communicate(timeout=30)
        except Exception:
            out, err = b"", b""
        return None, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), True


def arm_command(claude_cmd, model, settings_path):
    return list(claude_cmd) + [
        "-p", "--model", model, "--output-format", "json",
        "--max-turns", str(MAX_TURNS),
        "--setting-sources", "",             # ADK-264 a: no user, project or local settings
        "--settings", settings_path,
        "--strict-mcp-config",
        "--allowedTools", ALLOWED_TOOLS,
        "--disallowedTools", DISALLOWED_TOOLS,
    ]


def write_arm_settings(path):
    settings = {"permissions": {"allow": ALLOWED_TOOLS.split(","),
                                "deny": DISALLOWED_TOOLS.split(",")}}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------- run

def draw_for(task_id, draws_path, rng):
    for d in read_jsonl(draws_path):
        if d["task_id"] == task_id:
            return d["order"]
    order = list(ARMS)
    rng.shuffle(order)
    append_jsonl(draws_path, {"task_id": task_id, "order": order, "drawn_at": now()})
    return order


def run_arm(task, arm, cfg):
    tid = task["task_id"]
    repo = task["repo_path"]
    wt = os.path.join(cfg["scratch"], "%s-%s" % (tid, arm))
    base = {"task_id": tid, "arm": arm, "source": task.get("source"),
            "start_commit": task["start_commit"], "brief_sha256": task["brief_sha256"],
            "started_at": now()}
    try:
        repo_before = repo_state(repo)
        if os.path.exists(wt):
            raise RuntimeError("worktree path already exists: " + os.path.basename(wt))
        make_checkout(repo, task["start_commit"], wt)
        test_files = task.get("test_files") or []
        if test_files:
            copy_test_files(repo, task["target_commit"], test_files, wt)
        before = file_hashes(wt, test_files)
    except Exception as e:
        rec = dict(base, status="not_run", reason="environment: %s" % e, passed=False)
        append_jsonl(cfg["results"], rec)
        return rec

    with open(task["brief_file"], encoding="utf-8") as f:
        brief = f.read()
    cmd = arm_command(cfg["claude_cmd"], arm, cfg["settings"])
    t0 = time.time()
    rc, out, err, timed_out = run_with_limit(cmd, wt, brief, cfg["wall_limit"])
    wall = round(time.time() - t0, 1)

    try:
        rj = json.loads(out) if out.strip() else None
    except ValueError:
        rj = None
    stem = os.path.join(cfg["artifacts"], "%s-%s" % (tid, arm))
    with open(stem + ".json", "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    with open(stem + ".stderr.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(err)

    touched_all, diff = changes_since(wt, task["start_commit"])
    test_files = task.get("test_files") or []
    touched = [p for p in touched_all if p not in test_files]
    with open(stem + ".diff", "w", encoding="utf-8", newline="\n") as f:
        f.write(diff)
    after = file_hashes(wt, test_files)
    unchanged = before == after
    changed = bool(touched) or not unchanged

    status, cut_off, reason = classify(rj, rc, timed_out, changed, err)
    models, main, tok = usage_summary(rj)
    tu = transcript_usage(wt, t0 - 5, cfg.get("home"))
    # Turns and tokens come from the transcript for every arm, so a run cut off at the wall
    # limit (no JSON) is counted the same way as one that finished. Turns = model API calls.
    if tu:
        models, main, tok = tu["models"], tu["main"], tu["tokens"]
    rec = dict(base, status=status, reason=reason, cut_off=cut_off, wall_s=wall,
               claude_exit=rc, reported_models=models, arm_model=main, tokens=tok,
               usage_source="transcript" if tu else ("json" if rj else "none"),
               json_tokens=usage_summary(rj)[2] if rj else None,
               json_turns=(rj or {}).get("num_turns"),
               cost_usd=(rj or {}).get("total_cost_usd"),
               turns=tu["api_calls"] if tu else (rj or {}).get("num_turns"),
               subtype=(rj or {}).get("subtype"), session_id=(rj or {}).get("session_id"),
               paths_touched=touched, test_files_unchanged=unchanged)
    if status == "completed":
        dw = run_with_limit(cfg["bash_cmd"] + [task["done_when"]], wt, "",
                            int(task.get("done_when_timeout_s", 600)))
        done_exit = dw[0] if not dw[3] else -1
        with open(stem + ".done-when.txt", "w", encoding="utf-8", newline="\n") as f:
            f.write("exit=%s timed_out=%s\n--- stdout\n%s\n--- stderr\n%s\n" % (dw[0], dw[3], dw[1], dw[2]))
        allowed_ok = inside_allowed(touched, task["allowed_paths"])
        rec.update(done_when_exit=done_exit, inside_allowed=allowed_ok,
                   passed=grade(done_exit, touched, task["allowed_paths"], unchanged))
    else:
        rec.update(done_when_exit=None, inside_allowed=None, passed=False)
    repo_after = repo_state(repo)
    rec["source_repo_changed"] = repo_after != repo_before
    if rec["source_repo_changed"]:
        rec["source_repo_change"] = {k: [b, a] for k, b, a in
                                     zip(("head", "refs", "status"), repo_before, repo_after) if a != b}
    rec["ended_at"] = now()
    append_jsonl(cfg["results"], rec)          # the moment the arm ends
    remove_checkout(wt)
    return rec


def cmd_run(a):
    scratch = os.path.abspath(a.scratch)
    found = instruction_file_above(scratch)
    if found:
        sys.exit("refusing: scratch is under an instruction file (%s); arms would load it"
                 % os.path.basename(found))
    tasks = read_jsonl(a.tasks)
    for t in tasks:                      # a relative brief path is relative to the task list
        t["brief_file"] = os.path.join(os.path.dirname(os.path.abspath(a.tasks)), t["brief_file"])
    if a.only:
        tasks = [t for t in tasks if t["task_id"] in a.only]
    data = os.path.dirname(os.path.abspath(a.results))
    cfg = {"scratch": scratch, "results": a.results,
           "artifacts": os.path.join(data, "arms"),
           "settings": os.path.join(data, "arm-settings.json"),
           "claude_cmd": a.claude_cmd or [shutil.which("claude") or "claude"],
           "bash_cmd": [a.bash or shutil.which("bash") or "bash", "-c"],
           "wall_limit": a.wall_limit}
    if os.name == "nt" and "system32" in cfg["bash_cmd"][0].lower():
        sys.exit("refusing: bash resolves to the WSL launcher; pass --bash")
    draws = os.path.join(data, "draws.jsonl")
    rng = random.SystemRandom()
    # A usage-limit "not run" is not done: a resumed batch runs that arm again (ADK-278 a).
    done = {(r["task_id"], r["arm"]) for r in read_jsonl(a.results) if not is_limit(r)}
    for t in tasks:
        if sha256_file(t["brief_file"]) != t["brief_sha256"]:
            sys.exit("brief sha256 mismatch for %s" % t["task_id"])
        todo = [arm for arm in ARMS if (t["task_id"], arm) not in done]
        if not todo:
            continue
        if a.dry_run:
            print(t["task_id"], "would run", todo, arm_command(cfg["claude_cmd"], todo[0], cfg["settings"]))
            continue
        os.makedirs(scratch, exist_ok=True)
        os.makedirs(cfg["artifacts"], exist_ok=True)
        if not os.path.exists(cfg["settings"]):
            write_arm_settings(cfg["settings"])
        order = draw_for(t["task_id"], draws, rng)   # logged before the first arm
        for arm in order:
            if (t["task_id"], arm) in done:
                continue
            rec = run_arm(t, arm, cfg)
            tries = 0
            while is_limit(rec) and tries < a.limit_tries:
                tries += 1
                print("%s %s hit the usage window; waiting %d s (try %d of %d)"
                      % (t["task_id"], arm, a.limit_wait, tries, a.limit_tries), flush=True)
                time.sleep(a.limit_wait)
                rec = run_arm(t, arm, cfg)
            print("%s %s %s passed=%s %s" % (t["task_id"], arm, rec["status"], rec.get("passed"),
                                            rec.get("reason", "")), flush=True)
            if rec.get("source_repo_changed"):
                sys.exit("STOPPED: %s %s changed the source repository (HEAD, refs or main "
                         "working tree); inspect it before running anything else"
                         % (t["task_id"], arm))


# ---------------------------------------------------------------- table

def is_limit(rec):
    return rec.get("status") == "not_run" and str(rec.get("reason", "")).startswith("usage or rate limit")


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def pairs(results):
    """One row per task and arm: a completed row wins over any "not run" row (ADK-278 a:
    an arm stopped by the usage window is run again after a wait)."""
    by = {}
    for r in results:
        cur = by.setdefault(r["task_id"], {}).get(r["arm"])
        # a later completed row (a backfill of a cut-off run's usage) replaces an earlier one
        if cur is None or cur.get("status") != "completed" or r.get("status") == "completed":
            by[r["task_id"]][r["arm"]] = r
    return by


def summarize(tasks, results):
    by = pairs(results)
    task_ids = [t["task_id"] for t in tasks]
    complete = [tid for tid in task_ids
                if all(by.get(tid, {}).get(a, {}).get("status") == "completed" for a in ARMS)]
    incomplete = [tid for tid in task_ids if tid not in complete]
    per_arm = {}
    for arm in ARMS:
        rows = [by[tid][arm] for tid in complete]
        n = len(rows)
        per_arm[arm] = {
            "n": n,
            "passed": sum(1 for r in rows if r.get("passed")),
            # a run cut off at the wall limit reports no cost: average over runs that have one
            "cost": mean([r["cost_usd"] for r in rows if r.get("cost_usd") is not None]),
            "cost_n": sum(1 for r in rows if r.get("cost_usd") is not None),
            "turns": (sum(r.get("turns") or 0 for r in rows) / n) if n else None,
            "wall": (sum(r.get("wall_s") or 0 for r in rows) / n) if n else None,
            "models": sorted({r.get("arm_model") or "?" for r in rows}),
        }
    not_run = [(tid, arm, r.get("reason", "")) for tid, arms in by.items()
               for arm, r in arms.items() if r.get("status") == "not_run"]
    limit_waits = sum(1 for r in results if is_limit(r))
    repos = len({t["repo_path"] for t in tasks})
    return {"tasks": len(tasks), "complete": complete, "incomplete": incomplete,
            "repos": repos, "per_arm": per_arm, "not_run": not_run, "limit_waits": limit_waits}


def _label(arm, s):
    return "/".join(s["models"]) if s["models"] else arm


def render_table(tasks, results, selection_rule="(selection rule: see notes)"):
    s = summarize(tasks, results)
    pa = s["per_arm"]

    def cell(fn):
        return "; ".join("%s %s" % (_label(a, pa[a]), fn(pa[a])) for a in ARMS)

    def rate(x):
        return "%d/%d (%.0f%%)" % (x["passed"], x["n"], 100.0 * x["passed"] / x["n"]) if x["n"] else "not run"

    def money(x):
        if not x["n"]:
            return "not run"
        if x["cost"] is None:
            return "no cost reported (all %d cut off)" % x["n"]
        note = "" if x["cost_n"] == x["n"] else " (over %d of %d; cut-off runs report no cost)" % (x["cost_n"], x["n"])
        return "$%.2f%s" % (x["cost"], note)

    def turns(x):
        return "%.1f" % x["turns"] if x["turns"] is not None else "not run"

    def wall(x):
        return "%.1f min" % (x["wall"] / 60.0) if x["wall"] is not None else "not run"

    row = ["%d tasks, %d complete pairs; %d repos" % (s["tasks"], len(s["complete"]), s["repos"]),
           cell(rate), cell(money), cell(turns), cell(wall), OVERREAD_CELL]
    lines = ["# Pilot results (PILOT: enters no estimate)", "",
             "| " + " | ".join(TABLE_HEADERS) + " |",
             "|" + "---|" * len(TABLE_HEADERS),
             "| " + " | ".join(row) + " |", "",
             "Notes:", "",
             "- PILOT data under the pre-registration's section 3; it enters no estimate.",
             "- Selection rule: " + selection_rule,
             "- n = %d tasks; per-arm figures are over the %d complete pairs only." % (s["tasks"], len(s["complete"])),
             "- One machine: every run on the same PC.",
             "- Arms are named by the model each run reported, not the alias requested.",
             "- Incomplete pairs: " + (", ".join(s["incomplete"]) if s["incomplete"] else "none"),
             ]
    for tid, arm, reason in s["not_run"]:
        lines.append("  - %s %s not run: %s" % (tid, arm, reason))
    lines += ["", "## Per task", "", "| Task | Arm (reported) | Status | Passed | Cost | Turns | Wall s | Cut off |",
              "|---|---|---|---|---|---|---|---|"]
    by = pairs(results)
    for t in tasks:
        for arm in ARMS:
            r = by.get(t["task_id"], {}).get(arm)
            if not r:
                lines.append("| %s | %s | missing | | | | | |" % (t["task_id"], arm))
                continue
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t["task_id"], r.get("arm_model") or arm, r["status"], r.get("passed"),
                "" if r.get("cost_usd") is None else "$%.2f" % r["cost_usd"],
                r.get("turns"), r.get("wall_s"), r.get("cut_off")))
    return "\n".join(lines) + "\n"


def cmd_table(a):
    tasks = read_jsonl(a.tasks)
    rule = open(a.selection_rule, encoding="utf-8").read().strip() if a.selection_rule else "(not given)"
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_table(tasks, read_jsonl(a.results), rule))


# ---------------------------------------------------------------- packets

MODEL_WORDS = re.compile(r"claude[-\w.]*|sonnet|opus|fable|haiku", re.I)


def scrub(text):
    return MODEL_WORDS.sub("[model]", text)


def make_packets(tasks, results, n, artifacts, out_dir, rng):
    s = summarize(tasks, results)
    chosen = list(s["complete"])
    rng.shuffle(chosen)
    chosen = sorted(chosen[:n])
    briefs = {t["task_id"]: t["brief_file"] for t in tasks}
    mapping = {}
    os.makedirs(out_dir, exist_ok=True)
    for tid in chosen:
        arms = list(ARMS)
        rng.shuffle(arms)
        mapping[tid] = {"A": arms[0], "B": arms[1]}
        parts = ["Overread packet %s (PILOT)" % tid, "", "Brief:", ""]
        with open(briefs[tid], encoding="utf-8") as f:
            parts.append(scrub(f.read()))
        for label, arm in zip("AB", arms):
            with open(os.path.join(artifacts, "%s-%s.diff" % (tid, arm)), encoding="utf-8") as f:
                parts += ["", "=== Output %s: diff ===" % label, "", scrub(f.read())]
        with open(os.path.join(out_dir, "%s-packet.txt" % tid), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(parts) + "\n")
    with open(os.path.join(out_dir, "MAPPING-do-not-open.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(mapping, f, indent=2)
    return chosen


def cmd_packets(a):
    data = os.path.dirname(os.path.abspath(a.results))
    chosen = make_packets(read_jsonl(a.tasks), read_jsonl(a.results), a.pairs,
                          os.path.join(data, "arms"), a.out, random.SystemRandom())
    print("packets written for:", ", ".join(chosen))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--tasks", required=True)
    r.add_argument("--results", required=True)
    r.add_argument("--scratch", required=True)
    r.add_argument("--only", nargs="*")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--bash")
    r.add_argument("--claude-cmd", nargs="+", help="command for claude (default: claude on PATH)")
    r.add_argument("--wall-limit", type=int, default=WALL_LIMIT_S)
    r.add_argument("--limit-wait", type=int, default=1800,
                   help="seconds to wait after a usage-limit stop before running the arm again")
    r.add_argument("--limit-tries", type=int, default=8)
    r.set_defaults(fn=cmd_run)
    t = sub.add_parser("table")
    t.add_argument("--tasks", required=True)
    t.add_argument("--results", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--selection-rule", help="file holding the selection rule, word for word")
    t.set_defaults(fn=cmd_table)
    k = sub.add_parser("packets")
    k.add_argument("--tasks", required=True)
    k.add_argument("--results", required=True)
    k.add_argument("--pairs", type=int, default=3)
    k.add_argument("--out", required=True)
    k.set_defaults(fn=cmd_packets)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
