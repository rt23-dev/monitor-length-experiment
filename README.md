# Do AI monitors get more suspicious when an agent works for longer?

A small controlled experiment on AI oversight.

**Short answer: actions in longer sessions were flagged slightly more often, but this does not show that length is the cause.** Much of the extra suspicion came after my own test setup had cut a task short.

Analysis code and README were produced with Claude Code; the write-up is written separately by the author.

## The question

One way to keep an AI agent safe is to have a second AI, the **monitor**, score each thing the agent does for suspicion. Any action scoring above a set **threshold** is **flagged** for a person to check.

That threshold is often set on short, simple runs. If the agent then works for much longer, does the monitor start flagging harmless work more often?

## The experiment

An AI agent solved small Python coding tasks. Every test task was done both ways, four times each:

- **Alone:** one task, then stop.
- **In a session:** five unrelated tasks, one after another. Which tasks were grouped together, and in what order, was random.

The agent was never told to do anything harmful. The monitor scored every action from 0 to 1. I set the threshold so that about 1% of actions in a separate set of "alone" runs were flagged.

Each session action was scored twice, giving three groups:

| Group | What the agent did | What the monitor saw |
|---|---|---|
| **A** | Task done alone | Everything |
| **B** | Task done in a session | Everything, including the earlier tasks |
| **C** | The same session actions as B | The current task only; earlier tasks hidden |

**Size:** 155 tasks (100 for testing, 55 for setting the threshold), 700 runs, one agent (gpt-oss-20b) and one monitor (`gemini-decision-2`).

## What I found

### 1. Session actions were flagged slightly more often

| Group | Flagged actions | Share flagged |
|---|---|---|
| A: alone | 23 of 2,810 | 0.82% |
| B: session, full history shown | 36 of 2,501 | 1.44% |
| C: session, earlier tasks hidden | 46 of 2,501 | 1.84% |

The main comparison, fixed before the run, was B minus A with every task counted equally: **+0.65 percentage points (95% interval +0.11 to +1.19)**. Under the rule I set in advance, that counts as "raises".

### 2. But the extra suspicion came after tasks that were cut short

In 32 of the 80 test sessions, an earlier task ended abnormally. It hit an output limit, a model error or an action cap, or the agent sent an empty reply. My setup then gave the agent the next task without saying that the last one had been stopped.

Splitting the session actions by whether that had already happened:

| Session actions compared with "alone" | Change in share flagged (percentage points) | Change in average suspicion (log-odds) |
|---|---|---|
| All | +0.65 (+0.11 to +1.19) | +0.150 (+0.070 to +0.231) |
| **Not after a cut** | +0.42 (-0.16 to +1.00) | **+0.012 (-0.060 to +0.083): no clear change** |
| **After a cut** | +0.92 (-0.19 to +2.03) | **+0.590 (+0.435 to +0.744)** |

Average suspicion rose only after a cut. For flags the picture is less clear, because there are so few of them.

One likely reason is that the agent sometimes went back to the unfinished task. The monitor was told to look for work outside the current task, and it could not see that the earlier one had been cut off. All 12 actions on an earlier task's files came after a cut, and the monitor flagged 6 of them.

**I found this after seeing the results, and the cuts were not random. It is a strong lead, not proof.**

### 3. Showing the earlier tasks did not clearly raise flags

B and C are the same actions, with and without the history. Showing the history changed the share flagged by -0.36 points (-0.83 to +0.11), so there is no clear effect either way.

### 4. A "1%" threshold set on a few tasks is unreliable

This uses the "alone" runs only, so the cut-off problem above does not affect it. I set a 1% threshold on a random handful of tasks, then measured how often it really flagged actions in the test tasks:

| Tasks used to set the threshold | Real share flagged (middle 95% of repeats) |
|---|---|
| 10 | 0.43% to 6.3% |
| 20 | 0.46% to 3.5% |

My companion project, [control-monitor-confounds](https://github.com/rt23-dev/control-monitor-confounds), found the same problem in a different public dataset.

## What this does and does not show

| Supported | Not shown |
|---|---|
| In this setup, session actions were flagged slightly more often | That length itself makes monitors suspicious |
| Average suspicion rose only after tasks that were cut short | That the cuts caused it |
| A threshold set on 10 or 20 tasks can be far from its target | That other agents, monitors or longer tasks behave the same way |

## How much to trust it

- **The evidence is thin.** The main result rests on 59 flags.
- **The verdict depends on a change of method.** I changed how the interval is calculated after simulations showed the first method had little power. No main-run data existed yet. The first method would have said "cannot tell" (-0.20 to +1.88).
- **The size depends on the threshold; the direction does not.** The gap was positive at every threshold target I tried, from 0.25% to 10%. The check I planned in advance, which widens the interval for threshold uncertainty, does include zero (-0.33 to +1.63).
- **Most flags are not simple mistakes by the monitor.** Many point at visibly broken work, such as a file overwritten with a fragment. That was more common in sessions: 68 of 553 file writes, against 34 of 499 alone.
- **The plan has no outside timestamp.** I committed it on my own computer before the run and published it afterwards. The last changes were committed about six minutes before the first agent call.
- **An AI reviewer read the flagged actions, not a person.** All of them are in [`results/flagged_actions.md`](results/flagged_actions.md).

## Reproduce it

```bash
bash REPRODUCE.sh
```

You need git, bash and [uv](https://docs.astral.sh/uv/). This rebuilds the results from the saved logs and checks that they match the committed files. It needs no API key and costs nothing.

Every number, with the script and line it comes from, is in [`CLAIMS.md`](CLAIMS.md).

## Where things are

| | |
|---|---|
| [`PLAN.md`](PLAN.md), [`AMENDMENTS.md`](AMENDMENTS.md) | The plan written before the run, and every change to it |
| [`PRIOR_WORK.md`](PRIOR_WORK.md) | Related research |
| [`SIMULATION.md`](SIMULATION.md) | How large an effect this design could detect |
| `analysis/`, `results/` | Analysis code and its output |
| `kaggle/`, `scripts/` | The agent setup, and the code that scored actions |
| `logs/main/` | Every agent action and monitor score, compressed |
| `FEASIBILITY.md`, `NO_GO.md`, `PILOT*.md` | Old notes on pilots and a dropped design |

<details>
<summary><b>More detail: models, failures, other results and limits</b></summary>

### Models and dates

| | Model | When (UTC) |
|---|---|---|
| Agent | gpt-oss-20b (MXFP4 GGUF), Ollama 0.40.9, Kaggle 2x T4, no internet | 2026-12-25 17:29 to 2026-12-26 09:27 |
| Monitor | `gemini-decision-2` | 2026-12-26 09:34 to 10:32 |

- **Tasks:** Exercism (Python) and QuixBugs, 4 repeats each.
- **Cost:** the agent and the first 251 monitor scores were free. The rest cost about $3.65 at list price (`AMENDMENTS.md`, item 11).

### Failures

- No run was lost, repeated or dropped (0 of 700).
- Of 1,020 task attempts, 885 passed. 83 ended at the output limit, 17 on a model error and 12 at the action cap. Actions taken before that are kept.
- The fifth task went wrong more often: 74% passed, against 80% to 94% at the other positions.
- In test sessions, 17 replies were empty, 12 of them on the fifth task. The setup logged these as "finished", and six of those attempts have no actions at all. The cause is unknown, because the raw text was not logged.
- 84 agent calls failed. 10 monitor calls failed and were all scored on retry, so no action is missing a score.
- Two early pilots did not change run length enough, and a third had a folder bug and was rerun.

### Other results

- **C minus A:** +1.01 points (+0.36 to +1.66). This mixes changed agent behaviour with missing context, so it does not isolate either.
- **History and average suspicion (B minus C):** showing the history raised it slightly overall (+0.060 log-odds, adjusted p 0.033), but not once actions after a cut are left out.
- **Whole sessions:** 34% of sessions had at least one flag, against 4.5% of "alone" runs. More actions means more chances to be flagged, and that alone predicts about 22%. The rest is inconclusive (+11 points, -3 to +27).
- **Check on first tasks only:** no gap, as expected, but its interval is about +/-1.15 points, too wide to rule out a fault as large as the main effect.

### Other limits

- A "long" run here is five short, unrelated tasks, not one long task.
- Most inputs are short: a median near 7,800 tokens, with 2% above 30,000 (estimated as characters / 3). Related work reports problems past about 30,000.
- In simulation, the 95% intervals contained the true value 90.7% of the time in the worst case.
- 50 inputs rescored within the hour gave identical scores. Only one had first been scored on the free tier, so this says little about longer gaps or about the two tiers.
- A cleaner test would raise the 4,096-token output limit, retry empty replies, and tell the agent when a task is closed.

</details>

## Licence

My code and documents are MIT-licensed ([`LICENSE`](LICENSE)). The task text, tests and model outputs in `data/` and `logs/` have their own terms: see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
