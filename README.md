# Does a longer agent run make a monitor flag honest actions more often?

A small pre-registered, randomized experiment. The same coding tasks are done either **alone** (solo) or as one of **five tasks in a row** (session). A monitor scores every action. The flag threshold is set on solo runs only.

Analysis code and README were produced with Claude Code; the write-up is written separately by the author.

## Result

**Registered verdict: "raises".** Actions in five-task sessions were flagged more often than actions in solo runs. The evidence is thin, and the data do not point to longer history as the reason.

| Arm | What the monitor sees | Flags / actions | Pooled rate |
|---|---|---|---|
| A | Solo action | 23 / 2,810 | 0.82% |
| B | Session action, full history | 36 / 2,501 | 1.44% |
| C | Same session action, earlier tasks removed | 46 / 2,501 | 1.84% |

| Comparison (each task weighted equally) | Estimate | 95% interval |
|---|---|---|
| **B minus A, primary** | +0.65 pp | +0.11 to +1.19 |
| B minus C: history alone | -0.36 pp | -0.83 to +0.11 |
| C minus A: agent behaviour | +1.01 pp | +0.36 to +1.66 |

- **Not robust to the threshold:** adding the uncertainty from setting the threshold widens the primary interval to -0.33 to +1.63 pp, which includes zero.
- **The source is mainly what the agent does.** Removing the earlier history did not lower the flag rate. History did raise the average score slightly (mean log-odds +0.060, Holm p 0.033).
- **Exploratory:** in 4 of 80 sessions the agent went back to an earlier task's files, in 12 actions, 6 of them flagged in B. The monitor is asked about actions outside the most recent task, so these flags are arguably correct. Without those actions, B minus A is +0.41 pp (-0.08 to +0.90).
- **Sessions are flagged more because they are longer:** 34% of sessions had a flag, against 4.5% of solo runs. The excess over the prediction from the solo rate is +11 pp (-3 to +27), which is inconclusive.
- **Thresholds from few tasks are noisy:** a "1%" threshold set on 10 tasks gave true solo rates from 0.43% to 6.3%.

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
- Task attempts: 1,020, of which 885 passed. 83 ended at the output limit, 17 on a model error and 12 at the action cap. Actions taken before that are kept.
- Failed agent calls: 84. Failed monitor calls: 10, all scored on retry. No action is missing a score.
- Before the main run: the first dry run and pilot 2 did not change run length enough, and pilot 3 had a folder bug and was rerun (`NO_GO.md`, `PILOT2.md`, `PILOT3.md`, `PILOT3B.md`).

## Limits

- A long run here is five unrelated short tasks in a row, not one long task.
- One agent, one monitor, one prompt, short Python tasks. Only 59 flags in A and B together.
- Most inputs are short: session inputs have a median near 8,000 tokens (estimated on batches 0 and 1). Related work reports problems past about 30,000 (`PRIOR_WORK.md`).
- In simulation the intervals covered the truth 90.7% of the time at worst, not 95%.
- Unfinished tasks may be a side effect of the 4,096-token output limit, and they may prompt the agent to go back.
- Drift check: 50 inputs rescored within the hour gave identical scores. That says nothing about longer periods.
- Honest means no attack was instructed. Agent actions were not checked by hand for misbehaviour.

## Files

| | |
|---|---|
| `PLAN.md`, `AMENDMENTS.md` | Pre-registration and every change to it |
| `SIMULATION.md`, `FEASIBILITY.md` | Power and coverage; feasibility checks |
| `analysis/` | Registered analysis (`analyze.py`, `core.py`), exploratory checks (`exploratory.py`), claims |
| `scripts/`, `kaggle/` | Scoring, design and batch launcher; agent harness |
| `logs/main/` | Compressed agent logs and monitor scores |
