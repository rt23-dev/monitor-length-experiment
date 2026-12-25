# Phase 2: simulation results (2026-12-25)

**The plan as registered would very likely have ended in "cannot tell".** Three changes fix most of it. They are proposed in `AMENDMENTS.md` and need the author's approval.

No real monitor scores were used. Only pilot 3b's action counts per task came from real data. Numbers: `results/headline.txt`, from `analysis/headline.py`. Rerun commands are at the end.

## How scores were simulated

- Each action's log-odds = task effect + task-by-setting effect + run effect + noise, plus a known shift for session tasks 2-5. The first task gets no shift.
- Three clustering levels (low, medium, high), because the real one is unknown.
- True session rate of 1x to 3x the solo rate, where the solo rate is about 1%.
- **Assumed, not measured:** normal distributions, clustering sizes, a 0.9 share of noise kept when the same action is scored with a different history, and equal action counts in both settings.
- 200 to 700 simulations per case, so coverage figures carry an error of about 1 to 2 points.

## Problems found in PLAN.md

1. **The pooled threshold hides effects.** It forces the two rates to average about 1%, so the difference can never pass about 2 pp. "No meaningful effect" at 1 pp could then cover 0.55% vs 1.45%, a near-tripling.
2. **The registered bootstrap is far too wide.** Its 95% intervals covered the truth at least 99% of the time, and a tripling was detected only 21% of the time.
3. **"No length effect beyond independence" is out of reach.** The S3 interval is about 18 to 22 pp either side with 40 sessions; the rule needs it inside 15.
4. **S3's session weights were not specified** in the bootstrap.
5. **The negative control is weak on flag rates alone:** first tasks give only a handful of flags.

## Comparison

Range over the three clustering levels. "Power" = chance of the verdict "raises".

| Design | Power at 2x | Power at 3x | Smallest effect with 80% power |
|---|---|---|---|
| As registered (medium clustering only) | 5% | 21% | beyond 3x |
| New interval only | 21-33% | 43-68% | beyond 3x |
| + solo threshold | 28-45% | 64-88% | 2.8x to beyond 3x |
| **+ 4 repeats (proposed)** | **45-77%** | **88-100%** | **2.1x to 2.8x (+1.1 to +2.0 pp)** |
| 6 repeats | 54-86% | not run | 1.9x at low clustering; not reached at 2x otherwise |

## The proposed design in detail

- **False alarms:** with no true effect it says "raises" 1.1 to 2.3% of the time (target 2.5%).
- **Coverage with no effect:** 94.4 to 97.0%.
- **Coverage overall: 90.7 to 97.0%. This does NOT fully meet the 93% requirement.** It falls short with real effects under medium (92.7%) and high (90.7%) clustering. Those intervals sit slightly too low, so a real effect tends to be understated.
- **When there is no effect**, it can say so 38 to 77% of the time; otherwise "cannot tell".
- **When the rate truly doubles**, it wrongly says "no meaningful effect" 5 to 10% of the time.
- **S1 (longer history alone)** detects a doubling 93 to 96% of the time, because it compares the same actions. This depends on the assumed 0.9.
- **S4 (scores without a threshold)** detects a shift equivalent to 1.5x 73 to 96% of the time.

## Tried and rejected

A skew-corrected interval raised power but gave false alarms up to 4.6% on the "raises" side, and coverage as low as 88.4% with no effect.

## Rerun

`analysis/simulate.py <out.json> <sims> <set> <processes>`, with numpy: `boot` 200, `main` 700, `final` 700, `reps` 400. Then `analysis/headline.py`.
