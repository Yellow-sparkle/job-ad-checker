"""Ops row for the scorecard: how long each check takes and what it costs.

    python3 eval/ops_summary.py eval/batch3-run1.jsonl eval/batch3-run2.jsonl eval/batch3-run3.jsonl
    python3 eval/ops_summary.py eval/batch3-run1.calls.csv

Reads run files from app/export_eval.py (the "usage" field on each line) or the
per-call log it writes next to them (<run>.calls.csv). Plain code: no API key, no
cost, nothing leaves the machine, no ad text is read or printed.

What it reports, per file and for all files together:
  checks          checks with a result
  failed calls    API attempts that errored (only in .calls.csv files)
  seconds         median and p90 of the time for one check, end to end
                  (in .calls.csv) or the API call alone (in .jsonl)
  cost per check  mean and max, in US cents, against the PRD target of 1 cent
  tokens          mean input (incl. cached) and output tokens per check
"""
import csv
import json
import os
import statistics
import sys

TARGET_CENTS_PER_CHECK = 1.0


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f


def p90(values):
    if not values:
        return None
    v = sorted(values)
    k = max(0, int(round(0.9 * len(v) + 0.5)) - 1)
    return v[min(k, len(v) - 1)]


def rows_from_jsonl(path):
    """One row per check, from the usage field of each run line."""
    rows = []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        u = json.loads(line).get("usage") or {}
        rows.append({"ok": True, "seconds": _num(u.get("latency_s")),
                     "cost_usd": _num(u.get("cost_usd")),
                     "input_tokens": sum(_num(u.get(k)) or 0 for k in
                                         ("input_tokens", "cache_read_input_tokens",
                                          "cache_creation_input_tokens")),
                     "output_tokens": _num(u.get("output_tokens"))})
    return rows


def rows_from_csv(path):
    """One row per API attempt, from the per-call log."""
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        rows.append({"ok": r.get("ok") == "yes", "seconds": _num(r.get("check_seconds")),
                     "cost_usd": _num(r.get("cost_usd")),
                     "input_tokens": sum(_num(r.get(k)) or 0 for k in
                                         ("input_tokens", "cache_read_tokens", "cache_write_tokens")),
                     "output_tokens": _num(r.get("output_tokens"))})
    return rows


def load(path):
    return rows_from_csv(path) if path.endswith(".csv") else rows_from_jsonl(path)


def summarize(rows):
    ok = [r for r in rows if r["ok"]]
    secs = [r["seconds"] for r in ok if r["seconds"] is not None]
    cents = [r["cost_usd"] * 100 for r in ok if r["cost_usd"] is not None]
    tin = [r["input_tokens"] for r in ok if r["input_tokens"] is not None]
    tout = [r["output_tokens"] for r in ok if r["output_tokens"] is not None]
    return {
        "checks": len(ok), "failed_calls": len(rows) - len(ok),
        "median_s": statistics.median(secs) if secs else None, "p90_s": p90(secs),
        "max_s": max(secs) if secs else None,
        "mean_cents": statistics.mean(cents) if cents else None,
        "max_cents": max(cents) if cents else None,
        "total_usd": sum(cents) / 100 if cents else None,
        "mean_in_tokens": statistics.mean(tin) if tin else None,
        "mean_out_tokens": statistics.mean(tout) if tout else None,
    }


def line(name, s):
    if not s["checks"]:
        return f"{name}: no checks"
    f = lambda v, fmt: "n/a" if v is None else format(v, fmt)  # noqa: E731
    target = ""
    if s["mean_cents"] is not None:
        target = " (meets 1 cent target)" if s["max_cents"] <= TARGET_CENTS_PER_CHECK else \
            " (ABOVE 1 cent target on at least one check)"
    return (f"{name}: {s['checks']} checks, {s['failed_calls']} failed calls | "
            f"seconds median {f(s['median_s'], '.1f')}, p90 {f(s['p90_s'], '.1f')}, "
            f"max {f(s['max_s'], '.1f')} | cost per check mean {f(s['mean_cents'], '.2f')}c, "
            f"max {f(s['max_cents'], '.2f')}c{target}, total ${f(s['total_usd'], '.3f')} | "
            f"tokens per check {f(s['mean_in_tokens'], '.0f')} in / {f(s['mean_out_tokens'], '.0f')} out")


def main(paths):
    if not paths:
        sys.exit(__doc__)
    everything = []
    for p in paths:
        rows = load(p)
        everything += rows
        print(line(os.path.basename(p), summarize(rows)))
    if len(paths) > 1:
        print(line("ALL", summarize(everything)))


if __name__ == "__main__":
    main(sys.argv[1:])
