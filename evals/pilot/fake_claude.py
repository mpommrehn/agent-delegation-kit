#!/usr/bin/env python3
"""Stand-in for `claude -p` in the runner's tests. Behaviour comes from FAKE_MODE."""

import json
import os
import sys
import time


def out(obj):
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()


def usage(model):
    return {model: {"inputTokens": 10, "outputTokens": 20, "cacheReadInputTokens": 30,
                    "cacheCreationInputTokens": 40, "costUSD": 0.5}}


def main():
    sys.stdin.read()
    args = sys.argv[1:]
    model = "claude-%s-test" % args[args.index("--model") + 1]
    with open(os.environ.get("FAKE_LOG", os.devnull), "a") as f:
        draws = os.environ.get("FAKE_DRAWS")
        seen = open(draws).read() if draws and os.path.exists(draws) else ""
        f.write(json.dumps({"argv": args, "cwd": os.getcwd(), "draws_seen": seen}) + "\n")
    mode = os.environ.get("FAKE_MODE", "pass")
    if mode.startswith("per-model:"):
        mode = dict(p.split("=") for p in mode[10:].split(","))[args[args.index("--model") + 1]]
    ok = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 5,
          "total_cost_usd": 0.5, "modelUsage": usage(model), "result": "done", "session_id": "s"}
    if mode in ("pass", "outside", "edit_test", "wrong"):
        with open(os.path.join("src", "calc.py"), "w", newline="\n") as f:
            f.write("wrong\n" if mode == "wrong" else "fixed\n")
        if mode == "outside":
            with open("README.md", "w", newline="\n") as f:
                f.write("touched\n")
        if mode == "edit_test":
            with open(os.path.join("tests", "test_calc.py"), "a", newline="\n") as f:
                f.write("# weakened\n")
        out(ok)
    elif mode == "branch":
        import subprocess
        subprocess.run(["git", "checkout", "-q", "-b", "fix1"], check=True)
        with open(os.path.join("src", "calc.py"), "w", newline="\n") as f:
            f.write("fixed\n")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t",
                        "commit", "-q", "-am", "fix"], check=True)
        out(ok)
    elif mode == "escape":
        with open(os.path.join(os.environ["FAKE_REPO"], "README.md"), "w", newline="\n") as f:
            f.write("escaped\n")
        out(ok)
    elif mode == "limit-once":
        state = os.environ["FAKE_STATE"]
        if not os.path.exists(state):
            open(state, "w").close()
            out({"type": "result", "subtype": "error_during_execution", "is_error": True,
                 "num_turns": 0, "total_cost_usd": 0, "modelUsage": {},
                 "result": "Claude usage limit reached"})
            sys.exit(1)
        with open(os.path.join("src", "calc.py"), "w", newline="\n") as f:
            f.write("fixed\n")
        out(ok)
    elif mode == "limit":
        out({"type": "result", "subtype": "error_during_execution", "is_error": True, "num_turns": 0,
             "total_cost_usd": 0, "modelUsage": {}, "result": "Claude usage limit reached"})
        sys.exit(1)
    elif mode == "maxturns":
        out(dict(ok, subtype="error_max_turns", is_error=True, num_turns=61))
        sys.exit(1)
    elif mode == "crash":
        sys.stderr.write("spawn failed\n")
        sys.exit(2)
    elif mode == "sleep":
        time.sleep(30)


if __name__ == "__main__":
    main()
