#!/usr/bin/env python3
"""Tests for run_pilot.py. Run: python -m unittest discover -s evals/pilot -p "test_*.py" """

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_pilot as rp  # noqa: E402

FAKE = os.path.join(HERE, "fake_claude.py")


def git(args, cwd):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t"] + args,
                   cwd=cwd, check=True, capture_output=True)


def done(status="completed", passed=True, cost=1.0, turns=10, wall=60.0, model="m", tid="T01", arm="sonnet"):
    # the fields the pass rule reads: a passing row has a green grader inside its paths
    return {"task_id": tid, "arm": arm, "status": status, "passed": passed, "cost_usd": cost,
            "turns": turns, "wall_s": wall, "arm_model": model, "reason": "" if status == "completed" else "limit",
            "cut_off": False, "done_when_exit": 0 if passed else 1, "inside_allowed": True,
            "test_files_unchanged": True}


class Grading(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(rp.grade(0, ["src/a.py"], ["src/"], True))

    def test_done_when_fails(self):
        self.assertFalse(rp.grade(1, ["src/a.py"], ["src/"], True))

    def test_outside_allowed(self):
        self.assertFalse(rp.grade(0, ["src/a.py", "README.md"], ["src/"], True))

    def test_prefix_is_a_directory_not_a_string(self):
        self.assertFalse(rp.inside_allowed(["srcfoo/a.py"], ["src"]))
        self.assertTrue(rp.inside_allowed(["src/a.py"], ["src"]))
        self.assertTrue(rp.inside_allowed(["setup.py"], ["setup.py"]))

    def test_test_file_edited(self):
        self.assertFalse(rp.grade(0, ["src/a.py"], ["src/"], False))

    def test_no_changes_still_graded_by_done_when(self):
        self.assertTrue(rp.grade(0, [], ["src/"], True))

    def test_litter_ignored(self):
        self.assertTrue(rp.ignored("src/__pycache__/a.cpython-313.pyc"))
        self.assertFalse(rp.ignored("src/a.py"))


class Classify(unittest.TestCase):
    def test_usage_limit_before_work_is_not_run(self):
        st, cut, _ = rp.classify({"is_error": True, "num_turns": 0, "result": "usage limit reached"}, 1, False, False)
        self.assertEqual((st, cut), ("not_run", False))

    def test_env_failure_without_json_is_not_run(self):
        self.assertEqual(rp.classify(None, 2, False, False, "spawn failed")[0], "not_run")

    def test_no_json_but_changes_is_completed(self):
        self.assertEqual(rp.classify(None, 2, False, True)[0], "completed")

    def test_turn_cap_is_completed_cut_off(self):
        self.assertEqual(rp.classify({"subtype": "error_max_turns", "is_error": True, "num_turns": 61}, 1, False, True)[:2],
                         ("completed", True))

    def test_timeout_is_completed_cut_off(self):
        self.assertEqual(rp.classify(None, None, True, False)[:2], ("completed", True))

    def test_error_after_work_is_completed(self):
        self.assertEqual(rp.classify({"is_error": True, "num_turns": 9, "subtype": "error_during_execution",
                                      "result": "boom"}, 1, False, True)[0], "completed")

    def test_success(self):
        self.assertEqual(rp.classify({"is_error": False, "num_turns": 3, "subtype": "success"}, 0, False, True)[0],
                         "completed")


class Table(unittest.TestCase):
    tasks = [{"task_id": t, "repo_path": r} for t, r in (("T01", "a"), ("T02", "b"), ("T03", "a"))]

    def results(self):
        return [done(tid="T01", arm="sonnet", passed=True, cost=1.0, turns=10, wall=60, model="S"),
                done(tid="T01", arm="opus", passed=True, cost=3.0, turns=20, wall=120, model="O"),
                done(tid="T02", arm="sonnet", passed=False, cost=2.0, turns=30, wall=180, model="S"),
                done(tid="T02", arm="opus", passed=True, cost=5.0, turns=40, wall=240, model="O"),
                done(tid="T03", arm="sonnet", passed=True, cost=9.0, turns=99, wall=999, model="S"),
                done(tid="T03", arm="opus", status="not_run", passed=False, cost=None, model=None)]

    def test_arithmetic_over_complete_pairs_only(self):
        s = rp.summarize(self.tasks, self.results())
        self.assertEqual(s["complete"], ["T01", "T02"])
        self.assertEqual(s["incomplete"], ["T03"])
        self.assertEqual(s["repos"], 2)
        self.assertEqual((s["per_arm"]["sonnet"]["passed"], s["per_arm"]["sonnet"]["n"]), (1, 2))
        self.assertAlmostEqual(s["per_arm"]["sonnet"]["cost"], 1.5)
        self.assertAlmostEqual(s["per_arm"]["opus"]["cost"], 4.0)
        self.assertAlmostEqual(s["per_arm"]["opus"]["turns"], 30.0)
        self.assertAlmostEqual(s["per_arm"]["sonnet"]["wall"], 120.0)
        self.assertEqual(len(s["not_run"]), 1)

    def test_headers_exact_and_labelled(self):
        md = rp.render_table(self.tasks, self.results(), "RULE")
        self.assertIn("| " + " | ".join(rp.TABLE_HEADERS) + " |", md)
        self.assertIn("PILOT", md)
        self.assertIn("One machine", md)
        self.assertIn("T03 opus not run", md)
        self.assertIn("S 1/2 (50%)", md)
        self.assertIn("O $4.00", md)
        self.assertNotIn("| a |", md)

    def test_model_rows_layout(self):
        tasks = [{"task_id": "T01", "repo_path": "a", "source": 1}, {"task_id": "T02", "repo_path": "a", "source": 1},
                 {"task_id": "T03", "repo_path": "b", "source": 3}]
        rows = [done(tid="T01", arm="sonnet", passed=True, cost=1.0, turns=10, wall=120, model="S"),
                done(tid="T01", arm="opus", passed=False, cost=3.0, turns=20, wall=240, model="O"),
                done(tid="T02", arm="sonnet", passed=True, cost=2.0, turns=30, wall=600, model="S"),
                done(tid="T02", arm="opus", passed=True, cost=5.0, turns=40, wall=300, model="O"),
                done(tid="T03", arm="sonnet", passed=False, cost=4.0, turns=50, wall=60, model="S"),
                dict(done(tid="T03", arm="opus", passed=True, cost=None, turns=60, wall=1200, model="O"),
                     cut_off=True)]
        md = rp.render_model_table(tasks, rows, "PILOT CAPTION", fails_at_start=["T01", "T03"])
        self.assertIn("| S | 1 of 2 | $2.00 ($1.00 to $4.00) | 30 (10 to 50) | 2 min (1 to 10) |", md)
        self.assertIn("| O | 0 of 2 | $4.00 ($3.00 to $5.00) |", md)        # cut-off run has no cost
        self.assertIn("| T01 | replay | yes | pass | fail | sonnet |", md)
        self.assertIn("| T03 | new, test-first | yes | fail | cut off (checker green) |  |", md)
        self.assertIn("already passes before any change (T02), left out of the pass column: sonnet 1 of 1; opus 1 of 1", md)

    def test_overread_direction(self):
        rows = [done(tid="T01", arm="sonnet", passed=True), done(tid="T01", arm="opus", passed=False),
                done(tid="T02", arm="sonnet", passed=True), done(tid="T02", arm="opus", passed=True)]
        mapping = {"T01": {"A": "opus", "B": "sonnet"}, "T02": {"A": "sonnet", "B": "opus"}}
        marks = "T01 A: yes\nT01 B: no\nT01 minutes: 6\n\nT02 A: unsure\nT02 B: yes\nT02 minutes: 10\n"
        line = rp.overread_summary(marks, mapping, rows)
        self.assertEqual(line, "Blind overread of 2 pairs: changed the checker's verdict on 2 of 3 runs "
                               "(too generous 1, too strict 1; unsure 1); minutes per pair 8 (6 to 10).")

    def test_packets_write_a_marks_sheet(self):
        tmp = tempfile.mkdtemp()
        try:
            arms_dir = os.path.join(tmp, "arms")
            os.makedirs(arms_dir)
            brief = os.path.join(tmp, "b.md")
            open(brief, "w").write("brief\n")
            for a in rp.ARMS:
                open(os.path.join(arms_dir, "T01-%s.diff" % a), "w").write("diff\n")
            tasks = [{"task_id": "T01", "repo_path": "r", "brief_file": brief}]
            rows = [done(tid="T01", arm=a) for a in rp.ARMS]
            rp.make_packets(tasks, rows, 1, arms_dir, os.path.join(tmp, "out"), random.Random(1))
            sheet = open(os.path.join(tmp, "out", "OVERREAD-MARKS.md")).read()
            self.assertIn("T01 A: \nT01 B: \nT01 minutes: ", sheet)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_repos_counted_by_name_and_subset_line(self):
        tasks = [{"task_id": "T01", "repo_path": "C:/x/kit", "source": 1},
                 {"task_id": "T02", "repo_path": "C:/scratch/prospective/kit", "source": 3}]
        rows = [done(tid="T01", arm="sonnet", passed=True), done(tid="T01", arm="opus", passed=False),
                done(tid="T02", arm="sonnet", passed=True), done(tid="T02", arm="opus", passed=True)]
        self.assertEqual(rp.summarize(tasks, rows)["repos"], 1)
        md = rp.render_table(tasks, rows, "RULE", fails_at_start=["T01"])
        self.assertIn("fails at the start commit, the only ones that can separate the arms on passing "
                      "(T01; 1 complete pairs): sonnet 1/1; opus 0/1", md)
        self.assertIn("New, test-first work (source 3) (T02; 1 complete pairs): sonnet 1/1; opus 1/1", md)

    def test_empty_results(self):
        md = rp.render_table(self.tasks, [])
        self.assertIn("not run", md)


class Transcript(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.wt = os.path.join(self.home, "runs", "T01-opus")
        self.d = rp.transcript_dir(self.wt, self.home)
        os.makedirs(self.d)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def write(self, name, lines):
        with open(os.path.join(self.d, name), "w", encoding="utf-8", newline="\n") as f:
            for e in lines:
                f.write(json.dumps(e) + "\n")

    @staticmethod
    def msg(mid, model, out):
        return {"type": "assistant", "message": {"id": mid, "model": model, "usage": {
            "input_tokens": 1, "output_tokens": out, "cache_read_input_tokens": 100,
            "cache_creation_input_tokens": 10}}}

    def test_dir_name(self):
        self.assertTrue(os.path.basename(self.d).endswith("-runs-T01-opus"))
        self.assertNotIn(":", os.path.basename(self.d))

    def test_dedupes_streamed_blocks_and_sums(self):
        m1 = self.msg("a", "claude-opus-test", 5)
        self.write("s.jsonl", [m1, m1, self.msg("b", "claude-opus-test", 7), {"type": "user"}])
        u = rp.transcript_usage(self.wt, 0, self.home)
        self.assertEqual(u["api_calls"], 2)
        self.assertEqual(u["tokens"], {"input": 2, "output": 12, "cache_read": 200, "cache_write": 20})
        self.assertEqual(u["main"], "claude-opus-test")

    def test_ignores_transcripts_older_than_the_run(self):
        self.write("old.jsonl", [self.msg("x", "claude-old", 50)])
        os.utime(os.path.join(self.d, "old.jsonl"), (1000, 1000))
        self.write("new.jsonl", [self.msg("y", "claude-new", 3)])
        u = rp.transcript_usage(self.wt, 2000, self.home)
        self.assertEqual(u["models"], ["claude-new"])

    def test_no_transcript(self):
        self.assertIsNone(rp.transcript_usage(os.path.join(self.home, "nowhere"), 0, self.home))


class CostCell(unittest.TestCase):
    def test_cut_off_run_has_no_cost_not_zero(self):
        tasks = [{"task_id": "T1", "repo_path": "r"}]
        rows = [{"task_id": "T1", "arm": "sonnet", "status": "completed", "passed": True,
                 "cost_usd": 2.0, "turns": 4, "wall_s": 60, "arm_model": "s"},
                {"task_id": "T1", "arm": "opus", "status": "completed", "passed": True,
                 "cost_usd": None, "turns": 9, "wall_s": 1200, "arm_model": "o", "cut_off": True}]
        s = rp.summarize(tasks, rows)
        self.assertEqual(s["per_arm"]["sonnet"]["cost"], 2.0)
        self.assertIsNone(s["per_arm"]["opus"]["cost"])
        self.assertIn("no cost reported", rp.render_table(tasks, rows))

    def test_later_completed_row_replaces_earlier(self):
        rows = [{"task_id": "T1", "arm": "opus", "status": "completed", "turns": None},
                {"task_id": "T1", "arm": "opus", "status": "completed", "turns": 26}]
        self.assertEqual(rp.pairs(rows)["T1"]["opus"]["turns"], 26)


class ScratchCheck(unittest.TestCase):
    def test_refuses_under_instruction_file(self):
        d = tempfile.mkdtemp()
        try:
            open(os.path.join(d, "AGENTS.md"), "w").close()
            deep = os.path.join(d, "x", "y")
            os.makedirs(deep)
            self.assertTrue(rp.instruction_file_above(deep))
        finally:
            shutil.rmtree(d)

    def test_clean_tree_passes(self):
        d = tempfile.mkdtemp()
        try:
            self.assertIsNone(rp.instruction_file_above(d))
        finally:
            shutil.rmtree(d)


class EndToEnd(unittest.TestCase):
    """Real git worktrees, fake claude."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(self.repo, "src"))
        os.makedirs(os.path.join(self.repo, "tests"))
        git(["init", "-q"], self.repo)
        with open(os.path.join(self.repo, "src", "calc.py"), "w", newline="\n") as f:
            f.write("broken\n")
        with open(os.path.join(self.repo, "README.md"), "w", newline="\n") as f:
            f.write("readme\n")
        git(["add", "-A"], self.repo)
        git(["commit", "-q", "-m", "start"], self.repo)
        self.start = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True,
                                    text=True).stdout.strip()
        with open(os.path.join(self.repo, "tests", "test_calc.py"), "w", newline="\n") as f:
            f.write("# test\n")
        with open(os.path.join(self.repo, "src", "calc.py"), "w", newline="\n") as f:
            f.write("fixed\n")
        git(["add", "-A"], self.repo)
        git(["commit", "-q", "-m", "target"], self.repo)
        self.target = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True,
                                     text=True).stdout.strip()
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.data)
        self.brief = os.path.join(self.data, "T01.md")
        with open(self.brief, "w", newline="\n") as f:
            f.write("Make the tests pass.\n")
        task = {"task_id": "T01", "source": 2, "repo_path": self.repo, "start_commit": self.start,
                "target_commit": self.target, "test_files": ["tests/test_calc.py"],
                "brief_file": self.brief, "brief_sha256": rp.sha256_file(self.brief),
                "done_when": 'test "$(cat src/calc.py)" = fixed && test -f tests/test_calc.py',
                "allowed_paths": ["src/"], "done_when_timeout_s": 60}
        self.tasks = os.path.join(self.data, "tasks.jsonl")
        rp.append_jsonl(self.tasks, task)
        self.results = os.path.join(self.data, "results.jsonl")
        self.log = os.path.join(self.data, "fake.log")
        os.environ["FAKE_LOG"] = self.log
        os.environ["FAKE_DRAWS"] = os.path.join(self.data, "draws.jsonl")

    def tearDown(self):
        for k in ("FAKE_MODE", "FAKE_LOG", "FAKE_DRAWS"):
            os.environ.pop(k, None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *extra):
        rp.main(["run", "--tasks", self.tasks, "--results", self.results,
                 "--scratch", os.path.join(self.tmp, "scratch"),
                 "--claude-cmd", sys.executable, FAKE] + list(extra))
        return {r["arm"]: r for r in rp.read_jsonl(self.results)}

    def test_pair_pass_and_fail(self):
        os.environ["FAKE_MODE"] = "per-model:sonnet=pass,opus=outside"
        res = self.run_cli()
        self.assertTrue(res["sonnet"]["passed"])
        self.assertEqual(res["sonnet"]["paths_touched"], ["src/calc.py"])
        self.assertEqual(res["sonnet"]["reported_models"], ["claude-sonnet-test"])
        self.assertEqual(res["sonnet"]["tokens"], {"input": 10, "output": 20, "cache_read": 30, "cache_write": 40})
        self.assertFalse(res["opus"]["passed"])
        self.assertFalse(res["opus"]["inside_allowed"])
        self.assertEqual(res["opus"]["done_when_exit"], 0)
        wt = subprocess.run(["git", "worktree", "list"], cwd=self.repo, capture_output=True, text=True).stdout
        self.assertEqual(len(wt.strip().splitlines()), 1, "a worktree was added to the source repo")
        self.assertEqual(os.listdir(os.path.join(self.tmp, "scratch")), [], "checkouts not removed")
        self.assertTrue(os.path.exists(os.path.join(self.data, "arms", "T01-sonnet.diff")))

    def test_flags_passed_to_claude(self):
        os.environ["FAKE_MODE"] = "pass"
        self.run_cli()
        argv = json.loads(open(self.log).readline())["argv"]
        self.assertEqual(argv[argv.index("--max-turns") + 1], "60")
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "")
        self.assertEqual(argv[argv.index("--disallowedTools") + 1], "WebFetch,WebSearch,Agent")

    def test_write_to_source_repo_stops_batch(self):
        os.environ["FAKE_MODE"] = "escape"
        os.environ["FAKE_REPO"] = self.repo
        try:
            with self.assertRaises(SystemExit):
                self.run_cli()
        finally:
            os.environ.pop("FAKE_REPO", None)
        rows = rp.read_jsonl(self.results)
        self.assertEqual(len(rows), 1, "batch did not stop after the first arm")
        self.assertTrue(rows[0]["source_repo_changed"])

    def test_regrade_from_saved_diff(self):
        os.environ["FAKE_MODE"] = "pass"
        self.run_cli()
        # break the recorded grade, as a missing tool would have
        rows = rp.read_jsonl(self.results)
        for r in rows:
            r.update(passed=False, done_when_exit=127)
        open(self.results, "w").close()
        for r in rows:
            rp.append_jsonl(self.results, r)
        rp.main(["regrade", "--tasks", self.tasks, "--results", self.results,
                 "--scratch", os.path.join(self.tmp, "scratch"), "--only", "T01", "--reason", "test"])
        by = rp.pairs(rp.read_jsonl(self.results))
        self.assertTrue(by["T01"]["sonnet"]["regraded"])
        self.assertTrue(by["T01"]["sonnet"]["passed"])
        self.assertEqual(by["T01"]["opus"]["done_when_exit"], 0)

    def test_cut_off_run_is_not_a_pass_even_when_green(self):
        self.assertFalse(rp.grade(0, ["src/a.py"], ["src/"], True, cut_off=True))
        self.assertTrue(rp.grade(0, ["src/a.py"], ["src/"], True, cut_off=False))
        old_row = {"status": "completed", "cut_off": True, "done_when_exit": 0, "inside_allowed": True,
                   "test_files_unchanged": True, "passed": True}       # as the old runner wrote it
        self.assertFalse(rp.is_pass(old_row))
        tasks = [{"task_id": "T1", "repo_path": "r"}]
        rows = [dict(old_row, task_id="T1", arm="opus", turns=26, wall_s=1200, cost_usd=None),
                dict(old_row, task_id="T1", arm="sonnet", cut_off=False, turns=21, wall_s=719, cost_usd=0.47)]
        s = rp.summarize(tasks, rows)
        self.assertEqual((s["per_arm"]["opus"]["passed"], s["per_arm"]["opus"]["cut_off_green"]), (0, 1))
        self.assertEqual(s["per_arm"]["sonnet"]["passed"], 1)
        self.assertIn("counts as not passed", rp.render_table(tasks, rows))

    def test_timeout_row_is_not_passed_end_to_end(self):
        os.environ["FAKE_MODE"] = "sleep"
        res = self.run_cli("--wall-limit", "2")
        self.assertTrue(res["sonnet"]["cut_off"])
        self.assertFalse(res["sonnet"]["passed"])
        self.assertFalse(rp.is_pass(res["sonnet"]))

    def test_preflight_refuses_a_shell_without_tools(self):
        cfg = {"bash_cmd": [sys.executable, "-c", "import sys; sys.exit(1)"], "bash_env": None}
        with self.assertRaises(SystemExit):
            rp.preflight_bash(cfg)

    def test_bash_env_puts_the_bash_folder_first(self):
        env = rp.bash_env(sys.executable)
        self.assertTrue(env["PATH"].startswith(os.path.dirname(sys.executable)))

    def test_branch_and_commit_stay_in_scratch(self):
        os.environ["FAKE_MODE"] = "branch"
        res = self.run_cli()
        self.assertTrue(res["sonnet"]["passed"])
        self.assertFalse(res["sonnet"]["source_repo_changed"])
        self.assertEqual(res["sonnet"]["paths_touched"], ["src/calc.py"])
        refs = subprocess.run(["git", "for-each-ref", "refs/heads"], cwd=self.repo,
                              capture_output=True, text=True).stdout
        self.assertNotIn("fix1", refs)

    def test_clean_arm_leaves_source_repo_unchanged(self):
        os.environ["FAKE_MODE"] = "pass"
        res = self.run_cli()
        self.assertFalse(res["sonnet"]["source_repo_changed"])
        self.assertFalse(res["opus"]["source_repo_changed"])

    def test_test_file_edit_fails(self):
        os.environ["FAKE_MODE"] = "edit_test"
        res = self.run_cli()
        self.assertFalse(res["sonnet"]["test_files_unchanged"])
        self.assertFalse(res["sonnet"]["passed"])

    def test_wrong_fix_fails(self):
        os.environ["FAKE_MODE"] = "wrong"
        res = self.run_cli()
        self.assertNotEqual(res["sonnet"]["done_when_exit"], 0)
        self.assertFalse(res["sonnet"]["passed"])

    def test_limit_waits_then_runs_again(self):
        os.environ["FAKE_MODE"] = "limit-once"
        os.environ["FAKE_STATE"] = os.path.join(self.data, "fake.state")
        try:
            self.run_cli("--limit-wait", "0")
        finally:
            os.environ.pop("FAKE_STATE", None)
        rows = rp.read_jsonl(self.results)
        self.assertEqual(len(rows), 3, "one not-run row, then both arms completed")
        self.assertEqual(rows[0]["status"], "not_run")
        by = rp.pairs(rows)
        self.assertTrue(all(by["T01"][a]["status"] == "completed" for a in rp.ARMS))
        s = rp.summarize(rp.read_jsonl(self.tasks), rows)
        self.assertEqual(s["complete"], ["T01"])
        self.assertEqual(s["not_run"], [])
        self.assertEqual(s["limit_waits"], 1)

    def test_limit_tries_are_capped(self):
        os.environ["FAKE_MODE"] = "limit"
        self.run_cli("--limit-wait", "0", "--limit-tries", "2")
        rows = rp.read_jsonl(self.results)
        self.assertEqual(len(rows), 6, "3 tries per arm, then the batch moves on")
        self.assertEqual(rp.summarize(rp.read_jsonl(self.tasks), rows)["incomplete"], ["T01"])

    def test_limit_is_not_run(self):
        os.environ["FAKE_MODE"] = "limit"
        res = self.run_cli("--limit-tries", "0")
        self.assertEqual(res["sonnet"]["status"], "not_run")
        self.assertIsNone(res["sonnet"]["done_when_exit"])

    def test_timeout_is_cut_off(self):
        os.environ["FAKE_MODE"] = "sleep"
        res = self.run_cli("--wall-limit", "2")
        self.assertEqual(res["sonnet"]["status"], "completed")
        self.assertTrue(res["sonnet"]["cut_off"])
        self.assertFalse(res["sonnet"]["passed"])

    def test_draw_logged_before_first_arm(self):
        os.environ["FAKE_MODE"] = "pass"
        self.run_cli()
        first = json.loads(open(self.log).readline())
        self.assertIn('"T01"', first["draws_seen"])
        draws = rp.read_jsonl(os.environ["FAKE_DRAWS"])
        self.assertEqual(len(draws), 1)
        self.assertEqual(sorted(draws[0]["order"]), sorted(rp.ARMS))

    def test_resume_skips_done_arms(self):
        os.environ["FAKE_MODE"] = "pass"
        rp.append_jsonl(self.results, done(arm="sonnet"))
        rp.append_jsonl(os.environ["FAKE_DRAWS"], {"task_id": "T01", "order": ["sonnet", "opus"]})
        self.run_cli()
        rows = rp.read_jsonl(self.results)
        self.assertEqual([r["arm"] for r in rows], ["sonnet", "opus"])
        self.assertEqual(len(open(self.log).readlines()), 1)
        self.run_cli()
        self.assertEqual(len(rp.read_jsonl(self.results)), 2)

    def test_brief_hash_mismatch_stops(self):
        with open(self.brief, "a") as f:
            f.write("changed\n")
        with self.assertRaises(SystemExit):
            self.run_cli()

    def test_packets_blind(self):
        os.environ["FAKE_MODE"] = "pass"
        self.run_cli()
        out = os.path.join(self.data, "packets")
        chosen = rp.make_packets(rp.read_jsonl(self.tasks), rp.read_jsonl(self.results), 3,
                                 os.path.join(self.data, "arms"), out, random.Random(1))
        self.assertEqual(chosen, ["T01"])
        with open(os.path.join(out, "T01-packet.txt"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("sonnet", text.lower())
        self.assertNotIn("opus", text.lower())
        with open(os.path.join(out, "MAPPING-do-not-open.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(sorted(m["T01"].values()), sorted(rp.ARMS))


if __name__ == "__main__":
    unittest.main()
