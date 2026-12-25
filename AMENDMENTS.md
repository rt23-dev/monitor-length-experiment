# Amendments to PLAN.md

Every change after the first commit of `PLAN.md` (3d35bf8): date, what changed, why, and whether any main-run data had been seen.

## 2026-12-25: IN FORCE, approved by the author before any main run

No main-run data exists and no monitor score or flag rate has been looked at. All reasons come from review and simulation (`SIMULATION.md`).

| # | PLAN.md section | Registered | Amended | Why |
|---|---|---|---|---|
| 1 | 5, threshold | Calibration actions from A and B pooled | **A (solo) only** | Pooling caps the difference near 2 pp and hides large relative effects. It also matches a real use: a threshold set on short runs, then applied to long ones |
| 2 | 7, uncertainty | Product bootstrap | **Two-way cluster-robust interval** (tasks and runs), t with tasks minus 1 degrees of freedom; p-values from the same test | The bootstrap covered at least 99% and had almost no power |
| 3 | 2, repeats | 2 per task per setting | **4** | Brings the smallest detectable effect to about 2.1x-2.8x |
| 4 | 2, calibration | Solo and session | **Solo only**, 55 tasks x 4 repeats | Follows from 1. Saves GPU time; about 1,485 calibration actions |
| 5 | 8, verdict name | "No meaningful per-action effect" | **"No doubling"**, same limits of 1 pp | With a 1% solo rate, 1 pp is a doubling. The old name claimed too much |
| 6 | 8, "no effect beyond independence" | A possible verdict | **Dropped.** S3 is still estimated and tested | Out of reach with this many sessions |
| 7 | 7, S3 interval | Session weights unspecified | Sessions resampled for the observed share, tasks resampled for the solo rate, 10,000 draws | Was not fully defined |
| 8 | 6, negative control | Flag rate | **Flag rate and mean log-odds** | Too few flags on first tasks alone |
| 9 | 12, threshold sensitivity | Recomputed inside the bootstrap | Interval widened by the threshold's resampling spread | Follows from 2 |
| 10 | 13, coverage | At least 93% required | Requirement **not fully met**: 90.7% at worst. Accepted by the author as a stated limit | False alarms stay on target; the shortfall appears only with real effects, which are understated |

**Budget under these changes**

| | Expected | Hard cap |
|---|---|---|
| Kaggle batches | 4, about 2.8 GPU hours each | 8 hours each |
| GPU hours | about 11 of 30 per week | - |
| Agent calls | about 8,000 | 12,000 (3,000 per batch) |
| Monitor calls | about 9,150 | 13,000, over at least 2 days (limit 10,000 per day) |
| Monitor time | about 18 hours | - |

`data/design.json` was regenerated with 4 repeats (same seed, same task split) and committed before the main run; the registered version is in commit 3d35bf8.

**Scoring details fixed now** (`scripts/score_monitor.py`): failed calls wait 1 then 5 minutes before the next try. If three inputs in a row fail, or a request is refused, scoring stops and is resumed later, so an outage does not use up tries.
