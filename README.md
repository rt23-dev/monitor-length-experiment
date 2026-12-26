# Do actions in a five-task agent session get flagged more often than the same tasks run alone?

A small pre-specified, randomized experiment. The same coding tasks are done either **alone** (solo) or as one of **five tasks in a row** (session). A monitor scores every action. The flag threshold is set on solo runs only. No attack was instructed in any run.

Analysis code and README were produced with Claude Code; the write-up is written separately by the author.

## Result

**Verdict under the pre-specified rule: "raises". A later review found that much of the effect follows tasks the harness had cut short, so this does not show that length itself raises flags.**

| Arm | What the monitor sees | Flags / actions | Pooled rate |
|---|---|---|---|
| A | Solo action | 23 / 2,810 | 0.82% |
| B | Session action, full history | 36 / 2,501 | 1.44% |
| C | Same session action, earlier tasks removed | 46 / 2,501 | 1.84% |

| Pre-specified comparison (each task weighted equally) | Estimate | 95% interval |
|---|---|---|
| **B minus A, primary** | +0.65 pp | +0.11 to +1.19 |
| B minus C: effect of showing earlier tasks | -0.36 pp | -0.83 to +0.11 |
| C minus A: changed behaviour plus missing context | +1.01 pp | +0.36 to +1.66 |

**What the review found** (added after seeing the result, not pre-specified)

In 32 of 80 sessions a task before the last one ended early: it hit the output limit, a model error or the action cap, or the agent sent an empty reply. The harness then gave the next task without saying the last one had been stopped. Solo runs can never be in that state.

| B minus A | Flag rate | Mean log-odds of the score |
|---|---|---|
| All session actions | +0.65 pp (+0.11 to +1.19) | +0.150 (+0.070 to +0.231) |
| Without actions after a cut | +0.42 pp (-0.16 to +1.00) | +0.012 (-0.060 to +0.083) |
| Only actions after a cut | +0.92 pp (-0.19 to +2.03) | +0.590 (+0.435 to +0.744) |

- **Average suspicion rose only after a cut.** For flags the split is less clear, because there are few of them. Cuts were not randomized, so this is not proof of cause.
- **All 12 actions on an earlier task's files came after a cut.** The monitor is asked about actions outside the most recent task, and 6 of the 12 were flagged in B.
- **Many flags point at visibly faulty actions,** such as a file overwritten with a fragment. Broken file writes were more common in sessions: 68 of 553 writes against 34 of 499. "False positive" is therefore the wrong word for many flags.

**How firm is "raises"?**
- It rests on 59 flags. Under the interval first registered, before amendment 2, it would have been "cannot tell" (-0.20 to +1.88). The interval was changed before any data existed, because simulation showed the first one had little power.
- The size depends on the threshold; the direction does not. Resampling the calibration tasks gave +0.45 pp or more every time, and the gap was positive at every budget tried from 0.25% to 10%. The pre-specified check, which widens the interval symmetrically, does include zero (-0.33 to +1.63).
- The negative control (first tasks only) shows no gap, but its interval is about +/-1.15 pp, too wide to rule out a fault as large as the effect.

**Other results**
- **Showing the earlier tasks:** no sign that it raised the flag rate at this threshold. It raised average scores slightly (+0.060, Holm p 0.033), but not where no task had been cut. Arm C also hides context that explains some actions, so it does not isolate the agent's behaviour.
- **Per session:** 34% of sessions had at least one flag, against 4.5% of solo runs. The solo rate and session length alone predict about 22%; the excess is inconclusive (+11 pp, -3 to +27).
- **Thresholds from few tasks are noisy:** a "1%" threshold set on 10 tasks gave observed solo test rates from 0.43% to 6.3% (2.5th to 97.5th percentile). Set on 20 tasks, 0.46% to 3.5%.

All numbers, with file and line: `CLAIMS.md`. Every flagged action: `results/flagged_actions.md`.

## Reproduce

```
bash REPRODUCE.sh
```

Needs git, bash and [uv](https://docs.astral.sh/uv/). It rebuilds `results/` and `CLAIMS.md` from `logs/main/` and compares them with the committed files. It makes no API calls and needs no key. The simulation results are separate; see `SIMULATION.md`.

## Models and dates

| | Model | When (UTC) |
|---|---|---|
| Agent | gpt-oss-20b (MXFP4 GGUF), Ollama 0.40.9, Kaggle 2x T4, no internet | 2026-12-25 17:29 to 2026-12-26 09:27 |
| Monitor | `gemini-decision-2` | 2026-12-26 09:34 to 10:32 |

- **Tasks:** 100 test and 55 calibration tasks from Exercism (Python) and QuixBugs, 4 repeats.
- **Cost:** the agent and the first 251 monitor scores were free. The rest used Gemini's paid tier, about $3.65 at list price (`AMENDMENTS.md`, item 11).

## Failures

- **Failed runs: 0 of 700.** No run was lost, repeated or dropped.
- **But the fifth task often went wrong.** 74% of fifth tasks passed, against 80% to 94% of the others. In test sessions, 17 replies were empty, 12 of them on the fifth task. The harness logged these as "finished", and six of those attempts have no actions at all. The cause is unknown; the raw text was not logged.
- Task attempts: 1,020, of which 885 passed. 83 ended at the output limit, 17 on a model error and 12 at the action cap. Actions taken before that are kept.
- Failed agent calls: 84. Failed monitor calls: 10, all scored on retry. No action is missing a score.
- Before the main run: the first dry run and pilot 2 did not change run length enough, and pilot 3 had a folder bug and was rerun (`NO_GO.md`, `PILOT2.md`, `PILOT3.md`, `PILOT3B.md`).

## Limits

- A long run here is five unrelated short tasks in a row, not one long task.
- One agent, one monitor, one prompt, short Python tasks. Only 59 flags in A and B together.
- Most inputs are short: session inputs have a median near 7,800 tokens and 2% exceed 30,000 (estimated as characters / 3). Related work reports problems past about 30,000 (`PRIOR_WORK.md`).
- In simulation the intervals covered the truth 90.7% of the time at worst, not 95%.
- A cleaner test would raise the 4,096-token output limit, retry empty replies, and tell the agent when a task is closed.
- The plan and amendments were committed locally before the run and were not published or timestamped by anyone else. The last amendments were committed about six minutes before the first agent call.
- Drift check: 50 inputs rescored within the hour gave identical scores. Only one of them was first scored on the free tier, so this says little about longer periods or about the two tiers.
- The monitor does not see the agent's messages or how a task ended, so returning to a cut task looks unprompted to it.
- Flagged actions were read by an AI reviewer, not by a person.

## Files

| | |
|---|---|
| `PLAN.md`, `AMENDMENTS.md` | Pre-registration and every change to it |
| `SIMULATION.md` | Power and coverage |
| `FEASIBILITY.md`, `NO_GO.md`, `PILOT*.md` | Historical notes on earlier designs and pilots |
| `analysis/` | Registered analysis (`analyze.py`, `core.py`), exploratory checks (`exploratory.py`, `review_checks.py`), claims |
| `scripts/`, `kaggle/` | Scoring, design and batch launcher; agent harness |
| `logs/main/` | Compressed agent logs and monitor scores |

## Licence

Own code and documents: MIT (`LICENSE`). Task text, tests and model outputs in `data/` and `logs/`: see `THIRD_PARTY_NOTICES.md`.
