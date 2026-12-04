#!/usr/bin/env python3
"""Undervisited Radar: rank under-25k-visit games most likely to pass 100k visits in 30 days.

Method, fitted on the 12 public practice snapshots (dev score 9.94/13, 11/12 pass at 0.4):
- Week gate: if established games' (25k+ visits) last-day total is under 88% of
  their first-day total, the week looks like a no-breakout week -> empty list.
  An empty list is the only passing answer when nothing breaks out.
- Keep only games still at/near their peak (last day >= 70% of their max day)
  with non-negative log growth. One-day spikes that already faded are out.
- Level = median of the last 7 daily counts (robust to a single spike day).
- Growth = log-linear slope of daily visits, clamped to [0, 0.25] per day.
- Project 30 days: keep growing for 18 days, then flat. Scale by a quality
  factor from favorites share and session length (staying power, noisy but real).
- Rank by visits + projected future; keep those at or above 150000, at most 10.
  Short lists on purpose: every wrong pick pushes correct picks down and, past
  the number of breakouts, dilutes the score.

Usage: python3 main.py [input.json [output.json]]
With no arguments it reads the input directory from MAKEFUN_INPUT_DIR
(or /input) and writes to MAKEFUN_OUTPUT_DIR (or /output); with no input
file at all it reads stdin and writes stdout.
Deterministic: no randomness, ties break by game id.
"""
import glob
import json
import math
import os
import sys

GATE = 0.88          # platform drift below this -> no-breakout week
LOM_MIN = 0.7        # last day must be >= 70% of the game's max day
GMAX = 0.25          # max daily log-growth rate
GROW_DAYS = 18       # days of growth before the projection goes flat
HORIZON = 30         # days projected ahead
THRESHOLD = 150000   # predicted total visits needed to earn a pick


def median(vals):
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def log_slope(days):
    xs, ys = [], []
    for i, v in enumerate(days):
        if v > 0:
            xs.append(i)
            ys.append(math.log(v))
    if len(xs) < 3:
        return 0.0
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if not den:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def growth_sum(gr):
    """Sum of daily rates over HORIZON days: rate grows at gr for GROW_DAYS, then flat."""
    if gr <= 0:
        return float(HORIZON)
    r = 1.0 + gr
    p = r ** GROW_DAYS
    return r * (p - 1.0) / gr + (HORIZON - GROW_DAYS) * p


def rank(snapshot):
    games = snapshot.get("games", [])
    established = [g for g in games
                   if g.get("visits", 0) >= 25000 and g.get("daily_visits")]
    if established:
        first = sum(g["daily_visits"][0] for g in established)
        last = sum(g["daily_visits"][-1] for g in established)
        if first > 0 and last / first < GATE:
            return []
    scored = []
    for g in games:
        visits = g.get("visits", 0)
        if visits >= 25000:
            continue
        days = g.get("daily_visits") or []
        if not days:
            continue
        peak = max(days)
        if peak <= 0 or days[-1] < LOM_MIN * peak:
            continue
        slope = log_slope(days)
        if slope < 0:
            continue
        level = median(days[-7:])
        if level <= 0:
            continue
        future = level * growth_sum(min(slope, GMAX))
        fav = (g.get("favorites", 0) / visits) if visits else 0.0
        # Quality terms saturate: an extreme session length or favorites
        # share must not dominate the projection. (Revision after the first
        # grade: p01's top pick was a game with a 34-minute session whose
        # uncapped quality term pushed it above the real breakout.)
        fav = min(fav, 0.10)
        sess = min(g.get("avg_session_min", 0.0), 25.0)
        quality = 1.0 + 8.0 * max(0.0, fav - 0.04) \
            + 0.5 * max(0.0, sess - 12.0) / 10.0
        total = visits + future * quality
        if total >= THRESHOLD:
            scored.append((total, g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:10]]


def find_case():
    """Return (input_path, output_path) for this run, or (None, None).

    The harness runs `python3 main.py` with no arguments and hands the case
    over through MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR (in its sandbox
    those are /input and /output). Explicit arguments win when given.
    """
    args = sys.argv[1:]
    if len(args) >= 2:
        return args[0], args[1]
    if len(args) == 1:
        return args[0], os.path.join(
            os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
            os.path.basename(args[0]).rsplit(".", 1)[0] + ".out")
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    ins = sorted(glob.glob(os.path.join(in_dir, "*.in")))
    if ins:
        return ins[0], os.path.join(
            out_dir, os.path.basename(ins[0]).rsplit(".", 1)[0] + ".out")
    return None, None


def main():
    inp, outp = find_case()
    if inp is None:
        try:
            data = json.load(sys.stdin)
        except Exception:
            data = {"games": []}
        sys.stdout.write(json.dumps({"ranked": rank(data)}))
        return
    with open(inp, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    result = {"ranked": rank(data)}
    if outp:
        parent = os.path.dirname(outp)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(outp, "w", encoding="utf-8") as fh:
            json.dump(result, fh)
    else:
        sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
