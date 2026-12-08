#!/usr/bin/env python3
"""brownfield-bench: a small SWE-bench-style benchmark on a real repo.

Each task starts from a pinned commit of an existing codebase
(github.com/JosephNgabo/live-football-aws), sometimes with a bug planted in it.
A solver (a person or an AI coding agent) works in that copy. Hidden tests
decide the result, the same way SWE-bench does:

  FAIL_TO_PASS  hidden tests that fail at the start and must pass after the fix
  PASS_TO_PASS  the repo's own tests, which must still pass (nothing else broken)

Commands:
  python3 bench.py list                       show the tasks
  python3 bench.py setup 01                   create work/01-... and print the issue
  python3 bench.py grade 01 --solver human    grade the work, save the patch and result
  python3 bench.py check                      prove every task is valid (CI runs this)
  python3 bench.py report                     write results/results.md

Standard library only. Python 3.10+.
"""

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = HERE / "tasks"
WORK = HERE / "work"
RESULTS = HERE / "results"

SOURCE = "https://github.com/JosephNgabo/live-football-aws.git"
COMMIT = "e18beff15b9bf549ef5267cb271d4b287c5c48c1"
HIDDEN_DIR = "_hidden_tests"


# ---------- helpers ----------

def sh(cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=cwd, check=check, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def task_dirs():
    return sorted(p for p in TASKS.iterdir() if (p / "task.py").exists())


def find_task(tid):
    hits = [p for p in task_dirs() if p.name == tid or p.name.startswith(tid + "-")]
    if len(hits) != 1:
        sys.exit(f"No single task matches '{tid}'. Try: python3 bench.py list")
    return hits[0]


def load_meta(task):
    spec = importlib.util.spec_from_file_location(f"task_{task.name}", task / "task.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def apply_edits(repo, edits, label):
    """Exact text replacements. Each 'old' must appear exactly once."""
    for rel, old, new in edits:
        f = repo / rel
        text = f.read_text()
        n = text.count(old)
        if n != 1:
            raise RuntimeError(f"{label}: expected 1 match in {rel}, found {n}")
        f.write_text(text.replace(old, new))


def make_repo(task, dest, source):
    """Clone the pinned commit, plant the task, start a fresh git history."""
    meta = load_meta(task)
    sh(["git", "clone", "--quiet", source, str(dest)])
    sh(["git", "checkout", "--quiet", COMMIT], cwd=dest)
    apply_edits(dest, getattr(meta, "INJECT", []), "inject")
    # Fresh history: the solver can't 'git log' their way to the answer.
    shutil.rmtree(dest / ".git")
    sh(["git", "init", "--quiet"], cwd=dest)
    sh(["git", "add", "-A"], cwd=dest)
    sh(["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost",
        "commit", "--quiet", "-m", "Task start"], cwd=dest)
    return meta


def run_tests(repo, task):
    """Return (pass_to_pass_ok, fail_to_pass_ok, output)."""
    p2p = sh([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=repo, check=False)
    hidden = repo / HIDDEN_DIR
    shutil.rmtree(hidden, ignore_errors=True)
    shutil.copytree(task / "hidden", hidden)
    try:
        f2p = sh([sys.executable, "-m", "unittest", "discover", "-s", HIDDEN_DIR],
                 cwd=repo, check=False)
    finally:
        shutil.rmtree(hidden, ignore_errors=True)  # never leave the answers behind
    # A crash before any test runs is a broken task, not a "failing" solution.
    if "Ran " not in f2p.stdout or "Ran 0 tests" in f2p.stdout:
        raise RuntimeError("Hidden tests did not run:\n" + f2p.stdout[-2000:])
    out = "--- PASS_TO_PASS (repo tests) ---\n" + p2p.stdout + "\n--- FAIL_TO_PASS (hidden tests) ---\n" + f2p.stdout
    return p2p.returncode == 0, f2p.returncode == 0, out


# ---------- commands ----------

def cmd_list(_):
    for t in task_dirs():
        m = load_meta(t)
        print(f"{t.name:24} {m.KIND:9} {m.TITLE}")


def cmd_setup(args):
    task = find_task(args.task)
    dest = WORK / task.name
    if dest.exists():
        if not args.force:
            sys.exit(f"{dest} exists. Use --force to start again (your changes will be lost).")
        shutil.rmtree(dest)
    WORK.mkdir(exist_ok=True)
    try:
        make_repo(task, dest, args.source)
    except (subprocess.CalledProcessError, RuntimeError) as e:
        shutil.rmtree(dest, ignore_errors=True)  # never leave a half-made repo
        sys.exit(f"Setup failed, nothing was kept. Check your internet and try again.\n{getattr(e, 'output', e)}")
    print(f"Repo ready: {dest}\n")
    print((task / "task.md").read_text())
    print(f"When done:  python3 bench.py grade {args.task} --solver <name>")


def cmd_grade(args):
    task = find_task(args.task)
    repo = WORK / task.name
    if not repo.exists():
        sys.exit(f"Run 'python3 bench.py setup {args.task}' first.")
    sh(["git", "add", "-A"], cwd=repo)
    patch = sh(["git", "diff", "--cached"], cwd=repo).stdout
    p2p, f2p, out = run_tests(repo, task)
    passed = p2p and f2p
    print(out)
    print(f"{task.name}: {'PASS' if passed else 'FAIL'}  "
          f"(repo tests {'ok' if p2p else 'BROKEN'}, hidden tests {'ok' if f2p else 'failing'})")

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "patches").mkdir(exist_ok=True)
    (RESULTS / "patches" / f"{task.name}--{args.solver}.patch").write_text(patch)
    log = RESULTS / "results.json"
    rows = json.loads(log.read_text()) if log.exists() else []
    rows.append({
        "task": task.name, "solver": args.solver, "passed": passed,
        "pass_to_pass": p2p, "fail_to_pass": f2p,
        "lines_added": sum(1 for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")),
        "lines_removed": sum(1 for l in patch.splitlines() if l.startswith("-") and not l.startswith("---")),
        "graded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    log.write_text(json.dumps(rows, indent=2) + "\n")
    sys.exit(0 if passed else 1)


def cmd_check(args):
    """A task is valid only if: hidden tests FAIL at the start,
    and with the reference solution BOTH hidden and repo tests PASS."""
    ok_all = True
    with tempfile.TemporaryDirectory() as tmp:
        for task in task_dirs():
            dest = Path(tmp) / task.name
            meta = make_repo(task, dest, args.source)
            _, f2p_before, _ = run_tests(dest, task)
            apply_edits(dest, meta.SOLUTION, "solution")
            p2p_after, f2p_after, out = run_tests(dest, task)
            ok = (not f2p_before) and f2p_after and p2p_after
            ok_all &= ok
            print(f"{task.name:24} hidden fails at start: {'yes' if not f2p_before else 'NO'}  "
                  f"| reference passes: {'yes' if f2p_after and p2p_after else 'NO'}  "
                  f"-> {'VALID' if ok else 'INVALID'}")
            if not ok and args.verbose:
                print(out)
    sys.exit(0 if ok_all else 1)


def cmd_report(_):
    log = RESULTS / "results.json"
    rows = json.loads(log.read_text()) if log.exists() else []
    latest = {}
    for r in rows:  # keep the latest attempt per (task, solver)
        latest[(r["task"], r["solver"])] = r
    solvers = sorted({s for _, s in latest})
    tasks = [t.name for t in task_dirs()]
    lines = ["# Results", "", "| Task | " + " | ".join(solvers) + " |",
             "|---|" + "---|" * len(solvers)]
    for t in tasks:
        cells = []
        for s in solvers:
            r = latest.get((t, s))
            cells.append("—" if not r else ("PASS" if r["passed"] else "FAIL") + f" (+{r.get('lines_added', 0)}/-{r.get('lines_removed', 0)})")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    totals = [sum(1 for t in tasks if latest.get((t, s), {}).get("passed")) for s in solvers]
    lines.append("| **Score** | " + " | ".join(f"**{n}/{len(tasks)}**" for n in totals) + " |")
    (RESULTS / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    s = sub.add_parser("setup"); s.add_argument("task"); s.add_argument("--force", action="store_true")
    s.add_argument("--source", default=SOURCE); s.set_defaults(fn=cmd_setup)
    g = sub.add_parser("grade"); g.add_argument("task"); g.add_argument("--solver", required=True)
    g.set_defaults(fn=cmd_grade)
    c = sub.add_parser("check"); c.add_argument("--source", default=SOURCE)
    c.add_argument("-v", "--verbose", action="store_true"); c.set_defaults(fn=cmd_check)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
