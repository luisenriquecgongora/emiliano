#!/usr/bin/env python3
"""
harness-probe.py - Run one real goal through Emiliano and judge it by what changed, not by what it said.

Each run:
  1. creates a throwaway git worktree of the repo at HEAD (in the system temp folder; your checkout is
     never touched, and uncommitted changes there are not included),
  2. imports the engine from this checkout's source, so every run uses the code as it is now
     (a long-running `emiliano` process keeps the code it started with),
  3. runs the goal with the dispatcher, streaming the reply,
  4. lists the files that changed, runs an optional check command in the worktree,
  5. prints a verdict and saves a JSON report and the diff under ~/.emiliano/probes/.

Verdicts and exit codes, so an outer agent can loop on them:
  0 PASS          files changed and the check (if any) passed
  1 NO_CHANGES    the route answered but no file changed
  2 CHECK_FAILED  files changed but the check command failed
  3 ERROR         no route could run the goal

Usage (with the engine's virtualenv python):
    python scripts/harness-probe.py "fix the typo in README.md"
    python scripts/harness-probe.py "add a --version flag to cli.py" --check "pytest -q tests/test_cli.py"
    python scripts/harness-probe.py "..." --policy local            # local model only
    python scripts/harness-probe.py "..." --provider ollama --model qwen2.5-coder:14b
    python scripts/harness-probe.py "..." --harness codex --keep    # keep the worktree to inspect it
    python scripts/harness-probe.py "..." --goal-file task.md --json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "engine"))

VERDICT_CODES = {"PASS": 0, "NO_CHANGES": 1, "CHECK_FAILED": 2, "ERROR": 3}


def git(args, cwd, check=True) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", stdin=subprocess.DEVNULL)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return res.stdout


def changed_files(worktree: str) -> list[str]:
    git(["add", "-A", "-N"], worktree, check=False)
    out = git(["status", "--porcelain=v1", "-uall"], worktree)
    return [line[3:] for line in out.splitlines() if len(line) > 3]


async def run_goal(args, goal: str, worktree: str) -> dict:
    from emiliano.core.dispatcher import ExecutionDispatcher

    dispatcher = ExecutionDispatcher()
    notices = []

    def on_chunk(chunk: str) -> None:
        if not args.json:
            sys.stdout.write(chunk)
            sys.stdout.flush()

    def on_route(cap) -> None:
        if not args.json:
            print(f"\n[probe] trying {cap.display_name} ({cap.selected_model or cap.name})", flush=True)

    def on_notice(notice: dict) -> None:
        notices.append(notice)
        if not args.json:
            print(f"\n[probe] notice {notice.get('code')}: {notice.get('message')}", flush=True)

    route, reply, error = None, "", None
    try:
        cap, reply = await dispatcher.execute_task(
            goal, policy=args.policy, harness_override=args.harness, provider_override=args.provider,
            model_override=args.model, on_chunk=on_chunk, on_route_selected=on_route, on_notice=on_notice,
            timeout=args.timeout, workspace=worktree,
        )
        route = cap.display_name
    except Exception as e:  # every failure is a probe result, not a crash
        error = str(e)
    trace = dispatcher.last_trace
    attempts = [{k: a.get(k) for k in ("route", "model", "error", "duration_s") if k in a}
                for a in (getattr(trace, "attempts", None) or [])]
    return {"route": route, "reply": reply, "error": error, "notices": notices, "attempts": attempts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("goal", nargs="?", help="the task to give Emiliano")
    parser.add_argument("--goal-file", help="read the goal from a file instead")
    parser.add_argument("--repo", default=str(ROOT), help="git repository to run in (default: this one)")
    parser.add_argument("--check", help="shell command run in the worktree after the task; must exit 0")
    parser.add_argument("--policy", choices=["auto", "local", "harness", "api"], default=None)
    parser.add_argument("--harness", help="force a harness: claude, codex, agy, opencode")
    parser.add_argument("--provider", help="force a provider: ollama, anthropic, openai, ...")
    parser.add_argument("--model", help="model for the forced provider")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--keep", action="store_true", help="keep the worktree for inspection")
    parser.add_argument("--json", action="store_true", help="print only the JSON report")
    args = parser.parse_args()

    goal = Path(args.goal_file).read_text(encoding="utf-8") if args.goal_file else args.goal
    if not goal or not goal.strip():
        parser.error("give a goal or --goal-file")

    repo = git(["rev-parse", "--show-toplevel"], args.repo).strip()
    worktree = tempfile.mkdtemp(prefix="emiliano-probe-")
    git(["worktree", "add", "--detach", worktree, "HEAD"], repo)
    started = time.monotonic()
    try:
        result = asyncio.run(run_goal(args, goal, worktree))
        files = changed_files(worktree)
        diff = git(["diff", "HEAD"], worktree, check=False)

        check = None
        if args.check and files:
            res = subprocess.run(args.check, cwd=worktree, shell=True, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            check = {"command": args.check, "exit_code": res.returncode,
                     "output": (res.stdout + res.stderr)[-4000:]}

        if result["route"] is None:
            verdict = "ERROR"
        elif not files:
            verdict = "NO_CHANGES"
        elif check and check["exit_code"] != 0:
            verdict = "CHECK_FAILED"
        else:
            verdict = "PASS"
    finally:
        if not args.keep:
            git(["worktree", "remove", "--force", worktree], repo, check=False)

    report = {
        "verdict": verdict, "goal": goal, "route": result["route"], "error": result["error"],
        "attempts": result["attempts"], "notices": result["notices"], "changed_files": files,
        "check": check, "duration_s": round(time.monotonic() - started, 1),
        "reply": result["reply"][-4000:], "worktree": worktree if args.keep else None,
    }
    out_dir = Path.home() / ".emiliano" / "probes"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    (out_dir / f"{stamp}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if diff:
        (out_dir / f"{stamp}.diff").write_text(diff, encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"\n\n[probe] verdict: {verdict}")
        print(f"[probe] answered by: {report['route'] or '-'}")
        for a in report["attempts"]:
            status = f"failed: {(a.get('error') or '')[:120]}" if a.get("error") else "answered"
            print(f"[probe]   {a.get('route')} ({a.get('model') or '-'}): {status}")
        print(f"[probe] changed files: {', '.join(files) or 'none'}")
        if check:
            print(f"[probe] check `{check['command']}` exit {check['exit_code']}")
        if result["error"]:
            print(f"[probe] error: {result['error'][:400]}")
        print(f"[probe] report: ~/.emiliano/probes/{stamp}.json")
    return VERDICT_CODES[verdict]


if __name__ == "__main__":
    sys.exit(main())
