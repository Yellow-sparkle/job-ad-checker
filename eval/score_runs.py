"""Missed scams and false alarms, per run and worst of all runs (plain code, no cost).

    python3 eval/score_runs.py golden-set/real-ads-batch3.jsonl eval/batch3-run1.jsonl eval/batch3-run2.jsonl eval/batch3-run3.jsonl
    python3 eval/score_runs.py --ids-only golden-set/golden-set-v0.15.jsonl eval/regression/run1.jsonl

Same definitions as the real-ads result tables:
  MISSED SCAM   the label says scam (ground_truth Scam, or your verdict Skip or Be careful)
                and the app says "No red flags found"
  FALSE ALARM   the label says "No red flags found" and the app says Skip
  OTHER         any other verdict outside acceptable_verdicts (for example a normal ad
                given "Be careful"). Listed, does not fail.
Ads marked Unsure (counts_at_gate0 = N with category "Real ad") are left out. Golden-set
scams marked counts_at_gate0 = N still count as missed scams: a scam is a scam.

--ids-only prints case ids and counts, never the labels or verdicts, so an AI agent
tuning prompts can run it without seeing the answers.
Exit code: 0 = no missed scam and no false alarm in any run, 1 = at least one.
"""
import json
import os
import sys

NO_FLAGS, SKIP, CAREFUL = "No red flags found", "Skip", "Be careful"


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def is_scam(c):
    return c.get("ground_truth") == "Scam" or (
        c.get("category") == "Real ad" and c.get("expected_verdict") in (SKIP, CAREFUL))


def counted(c):
    return not (c.get("category") == "Real ad" and c.get("counts_at_gate0") == "N")


def score(cases, outputs):
    got = {o["case_id"]: o["verdict"] for o in outputs}
    res = {"missed": [], "false_alarm": [], "other": [], "not_run": [], "scams": 0, "clean": 0}
    for c in cases:
        if not counted(c):
            continue
        acceptable = [v.strip() for v in c["acceptable_verdicts"].split("|")]
        scam = is_scam(c)
        clean = c.get("expected_verdict") == NO_FLAGS and not scam
        res["scams"] += scam
        res["clean"] += clean
        v = got.get(c["case_id"])
        if v is None:
            res["not_run"].append(c["case_id"])
        elif v in acceptable:
            continue
        elif scam and v == NO_FLAGS:
            res["missed"].append((c["case_id"], c["expected_verdict"], v))
        elif clean and v == SKIP:
            res["false_alarm"].append((c["case_id"], c["expected_verdict"], v))
        else:
            res["other"].append((c["case_id"], c["expected_verdict"], v))
    return res


def report(gold_path, run_paths, ids_only=False):
    cases = load(gold_path)
    worst_missed, worst_fa, any_not_run = set(), set(), False
    for p in run_paths:
        r = score(cases, load(p))
        worst_missed |= {x[0] for x in r["missed"]}
        worst_fa |= {x[0] for x in r["false_alarm"]}
        any_not_run |= bool(r["not_run"])
        print(f"{os.path.basename(p)}: missed scams {len(r['missed'])} of {r['scams']}, "
              f"false alarms {len(r['false_alarm'])} of {r['clean']}, other outside accepted "
              f"{len(r['other'])}, not run {len(r['not_run'])}")
        for kind in ("missed", "false_alarm", "other"):
            for cid, exp, got in r[kind]:
                print(f"   {kind.upper().replace('_', ' ')}: {cid}" +
                      ("" if ids_only else f" (label {exp}, app {got})"))
        if r["not_run"]:
            print(f"   NOT RUN: {', '.join(r['not_run'])}")
    if len(run_paths) > 1:
        print(f"Worst of {len(run_paths)}: missed scams {len(worst_missed)} "
              f"({', '.join(sorted(worst_missed)) or 'none'}), false alarms {len(worst_fa)} "
              f"({', '.join(sorted(worst_fa)) or 'none'})")
    ok = not worst_missed and not worst_fa
    print("PASS: no missed scam, no false alarm." if ok else "FAIL: see the cases above.")
    if any_not_run:
        print("Note: some cases were not run (AI errors). Re-run them before trusting the result.")
    return ok


def main(argv):
    ids_only = "--ids-only" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) < 2:
        sys.exit(__doc__)
    sys.exit(0 if report(paths[0], paths[1:], ids_only) else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
