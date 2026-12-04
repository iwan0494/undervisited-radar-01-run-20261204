# Undervisited Radar

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](main.py)
[![make.fun bounty](https://img.shields.io/badge/make.fun-Undervisited_Radar-orange)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An offline forecaster for the make.fun **Undervisited Radar** bounty. It reads
one JSON snapshot of game records and ranks the under-25,000-visit games most
likely to pass 100,000 visits within the next 30 days.

## How it works

- **Week gate.** If established games' (25k+ visits) last-day total is under
  88% of their first-day total, the week looks like a no-breakout week, so the
  program outputs an empty list — the only passing answer then.
- **Sustained growth, not spikes.** Only games still at/near their peak
  (last day ≥ 70% of their max day) with non-negative log growth are kept.
  One-day spikes that already faded are out.
- **Robust level.** Level = median of the last 7 daily counts.
- **Projection.** Daily visits grow at the fitted log-linear slope (clamped to
  0.25/day) for 18 days, then stay flat, over a 30-day horizon. A quality
  factor from favorites share and session length (capped) scales the future.
- **Short lists on purpose.** Games are ranked by visits + projected future;
  only those at or above 150,000 are picked, at most 10. Wrong picks push
  correct picks down and dilute the score, so uncertain games are left out.

Names, creators, ids and snapshot dates carry no signal and are ignored.

## Run

```sh
python3 main.py
```

With no arguments the program reads the case from `MAKEFUN_INPUT_DIR`
(`/input` in the grader sandbox) and writes `{"ranked": [...]}` to
`MAKEFUN_OUTPUT_DIR` (`/output`). Explicit paths also work:

```sh
python3 main.py snapshot.in answer.out
```

Standard library only, deterministic, ~0.1 s per snapshot.

## Local grade

Dev grade on the 12 public practice snapshots + example: **92/100**
(12 of 13 cases pass; only p01 fails — one of its two breakouts is a
3-day-old launch whose early days decline, and the other is outranked by a
steep-growth game whose growth ends right after the snapshot).

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver docker
```
