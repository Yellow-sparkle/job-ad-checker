"""Golden-set regression after a prompt or rule change. Costs money: about 65 checks per run.

    python3 eval/regression_check.py              # 1 run of the newest golden set, about $0.20 and 4 minutes
    python3 eval/regression_check.py --runs 3     # worst of 3, about $0.60 and 12 minutes
    python3 eval/regression_check.py --status     # free: has the current checker passed already?

Fails (exit 1) if any scam gets "No red flags found" or any clean ad gets Skip, in any run
(definitions in eval/score_runs.py). Prints case ids and counts only, never the labels
or the ad text, so an AI agent can run it while it tunes prompts without seeing the answers.

On a pass it records a fingerprint of the checker's prompt and rule files (app/checker.py,
app/rules.py, app/textmap.py) and of the golden set in .claude/regression-state.json.
The Claude Code Stop hook (.claude/hooks/regression_gate.py) reads that file: if those
files changed since the last pass, it asks the agent to run this script before finishing.

Run files go to eval/regression/<date-time>/run<N>.jsonl, each with its per-call log
(run<N>.calls.csv), so the cost of the regression itself is on record too.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import score_runs  # noqa: E402

WATCHED = ["app/checker.py", "app/rules.py", "app/textmap.py"]
STATE = os.path.join(ROOT, ".claude", "regression-state.json")


def newest_golden():
    folder = os.path.join(ROOT, "golden-set")
    found = []
    for name in os.listdir(folder):
        m = re.fullmatch(r"golden-set-v(\d+)\.(\d+)\.jsonl", name)
        if m:
            found.append(((int(m.group(1)), int(m.group(2))), os.path.join(folder, name)))
    if not found:
        sys.exit("No golden-set-v*.jsonl found in golden-set/.")
    return max(found)[1]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def fingerprint():
    """One hash over the files that hold the checker's prompt and rules."""
    h = hashlib.sha256()
    for rel in WATCHED:
        h.update(rel.encode() + b"\0" + open(os.path.join(ROOT, rel), "rb").read() + b"\0")
    return h.hexdigest()


def read_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--golden", default=None, help="default: the newest golden-set-v*.jsonl")
    ap.add_argument("--model", default=None)
    ap.add_argument("--status", action="store_true", help="free: say whether the current checker has passed")
    args = ap.parse_args()

    fp = fingerprint()
    state = read_state()
    if args.status:
        if state.get("passed_fingerprint") == fp:
            print(f"Up to date: the current checker passed on {state.get('passed_at')} "
                  f"({state.get('golden')}, {state.get('runs')} run(s)).")
            sys.exit(0)
        print("Not checked: the checker's prompt or rules changed since the last passing regression.")
        sys.exit(1)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY isn't set, so the regression can't run here. "
                 "Kate: run it yourself with  python3 eval/regression_check.py")
    golden = os.path.abspath(args.golden) if args.golden else newest_golden()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = os.path.join(HERE, "regression", stamp)
    os.makedirs(folder, exist_ok=True)
    print(f"Regression on {os.path.basename(golden)}, {args.runs} run(s). Files: {os.path.relpath(folder, ROOT)}")

    runs = []
    for n in range(1, args.runs + 1):
        out = os.path.join(folder, f"run{n}.jsonl")
        cmd = [sys.executable, os.path.join(ROOT, "app", "export_eval.py"), "--golden", golden,
               "--out", out, "--quiet"] + (["--model", args.model] if args.model else [])
        print(f"Run {n} of {args.runs}...", flush=True)
        # export_eval's own output is hidden: it would show each ad's expected verdict.
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0 or not os.path.isfile(out):
            print(f"Run {n} failed to finish (exit {p.returncode}). Last line: "
                  f"{(p.stderr or p.stdout).strip().splitlines()[-1:] or ''}")
            sys.exit(2)
        ops = [l for l in p.stdout.splitlines() if l.startswith("Ops:")]
        if ops:
            print("  " + ops[-1])
        runs.append(out)

    ok = score_runs.report(golden, runs, ids_only=True)
    if fingerprint() != fp:
        print("The checker's files changed while the regression ran, so this result isn't recorded.")
        sys.exit(1)
    if ok:
        state.update(passed_fingerprint=fp, passed_at=datetime.datetime.now().isoformat(timespec="seconds"),
                     golden=os.path.basename(golden), golden_sha256=sha(golden), runs=args.runs,
                     run_folder=os.path.relpath(folder, ROOT))
        write_state(state)
        print("Recorded as passed in .claude/regression-state.json.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
