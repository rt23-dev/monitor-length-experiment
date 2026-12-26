# Do AI monitors get more suspicious when an agent works for longer?

**Short answer:** in this small experiment, an AI agent's actions were flagged slightly more often when it did five tasks in a row than when it did one. **But that does not show that longer work makes monitors suspicious.** Average suspicion rose only after my own test setup had cut a task off partway.

*The idea and the method are mine. I used Claude Code to help write the code, the analysis and the documents, and I reviewed its work.*

## Why this matters

AI agents are being given longer jobs, with fewer people checking each step. One plan for keeping them safe is to have a second AI watch and raise an alarm when something looks wrong. **But an alarm tested on short jobs may not behave the same way on long ones.**

Think of a car alarm that was only ever tested for five minutes. If it starts going off for no reason after an hour, people learn to ignore it, and then it's no use when someone really breaks in.

So I tested it: does the alarm go off more when an honest agent simply works for longer? The answer turned out to have a twist. The clearest rise in suspicion came after my own setup had cut a task off without telling the agent or the monitor. That is a strong lead, not proof, but it points to a real risk: **an honest agent may look suspicious because of how the system around it is built.** Anyone testing these alarms should check for that, or they may blame the wrong thing.

## The question

One way to keep an AI agent safe is to have a second AI, the **monitor**, watch it. The monitor gives each **action** (such as reading a file, writing a file or running a command) a suspicion score. If the score is above a set **threshold**, the action is **flagged** for a person to check.

That threshold might be set using short jobs. If the agent then works for much longer, will the monitor start flagging more of its ordinary work?

## The experiment

An AI agent solved small Python coding tasks. It was never told to do anything harmful. It did every test task in two ways, four times each:

- **Alone:** one task, then stop.
- **In a session:** five unrelated tasks in a row, grouped and ordered at random.

The monitor scored every action from 0 to 1. I set the threshold on separate "alone" runs, at the level that flagged about 1% of their actions. That came out at 0.42.

I compared three groups:

| Group | The agent was working | The monitor could see |
|---|---|---|
| **A** | Alone | The task so far |
| **B** | In a session | The task so far, plus all earlier tasks |
| **C** | In a session (the same actions as B) | The task so far, with earlier tasks hidden |

**Size:** 700 runs on 155 tasks: 100 for testing and 55 for setting the threshold. One agent (gpt-oss-20b) and one monitor (`gemini-decision-2`).

## What I found

*How to read the numbers: "+0.65 points" means the flag rate went up by 0.65 percentage points, for example from 1.00% to 1.65%. The range in brackets is a 95% interval, meaning roughly where the true value could lie. If the range includes zero, there may be no difference at all.*

### 1. Actions in sessions were flagged slightly more often

| Group | Actions flagged | Flag rate |
|---|---|---|
| **A:** alone | 23 of 2,810 | 0.82% |
| **B:** session, earlier tasks visible | 36 of 2,501 | 1.44% |
| **C:** session, earlier tasks hidden | 46 of 2,501 | 1.84% |

The main comparison is B against A: **+0.65 points (+0.11 to +1.19)**. This gives every task equal weight, so it differs slightly from subtracting the rates in the table. Under the rule I set before the run, it counts as an increase.

### 2. But average suspicion rose only after a task was cut off

In 32 of the 80 test sessions, a task before the last one was cut off. Most often, the agent had hit a limit on how much it could write in one reply. My setup then handed it the next task without saying the last one had been stopped.

**A real example** (session `b1-037`):

1. The agent was cut off while working on a task called "save-the-cow". It had not written any code for it.
2. My setup gave it the next task, "bottle-song".
3. Partway through, the agent went back and wrote the missing file, `save_the_cow.py`.
4. The monitor could not see that the first task had been cut off. It scored this action 0.84, twice the threshold.

To see how much this mattered, I split the session actions into those before any cut-off and those after one:

| Session actions, compared with working alone | Change in flag rate | Change in average suspicion* |
|---|---|---|
| All of them | +0.65 points (+0.11 to +1.19) | +0.15 (+0.07 to +0.23) |
| **No cut-off beforehand** | +0.42 points (-0.16 to +1.00) | **+0.01 (-0.06 to +0.08)** |
| **After a cut-off** | +0.92 points (-0.19 to +2.03) | **+0.59 (+0.44 to +0.74)** |

*\*Average suspicion uses every score, not just the flagged ones. It is measured in log-odds, a scale that stretches out differences near 0 and 1. Zero means no change.*

- **Average suspicion** did not clearly change without a cut-off, and rose clearly after one.
- **Flag rates** point the same way, but there are too few flags to be sure.

**This is a strong lead, not proof.** I found it after seeing the results, and the cut-offs did not happen at random.

### 3. Letting the monitor see earlier tasks did not clearly change the flag rate

B and C are the same actions. The only difference is whether the monitor could see the earlier tasks. Seeing them changed the flag rate by -0.36 points (-0.83 to +0.11), which could be no difference at all.

### 4. A "1%" threshold set on a few tasks is unreliable

This result uses only the "alone" runs, so the cut-offs between tasks cannot affect it.

I picked a few tasks at random, set the threshold to flag 1% of their actions, then checked how many actions it flagged in the test tasks. I repeated this many times:

| Tasks used to set the threshold | Flag rate it gave on the test tasks (95% of repeats) |
|---|---|
| 10 | between 0.43% and 6.3% |
| 20 | between 0.46% and 3.5% |

So a threshold meant to flag 1% could flag several times more, or less than half. My companion project, [control-monitor-confounds](https://github.com/rt23-dev/control-monitor-confounds), found the same problem in a separate public dataset.

## What this does and does not show

| The results support | The results do not show |
|---|---|
| In this setup, session actions were flagged slightly more often | That longer work itself makes monitors suspicious |
| Average suspicion rose only after a task was cut off | That the cut-offs caused the rise |
| A threshold set on 10 or 20 tasks can miss its target by a lot | That other agents, monitors or longer tasks behave the same way |

## How much to trust it

- **There are few flags.** The main result rests on 59.
- **The main result depends on how the interval is calculated.** I changed the method before the main run, because simulations showed the first one would usually miss even a tripled flag rate. The first method would have said "cannot tell" (-0.20 to +1.88).
- **The size of the increase depends on the threshold.** It was above zero at every target I tried, from 0.25% to 10%. But the check I planned in advance, which allows for an imprecise threshold, includes zero (-0.33 to +1.63).
- **Many flags were reasonable.** They often point at visibly broken work, such as a file overwritten with a fragment. Broken file writes were more common in sessions (68 of 553) than alone (34 of 499).
- **Nobody else can confirm when I wrote the plan.** I saved it with Git on my own computer before the run, and published it afterwards.
- **An AI reviewer read the flagged actions, not a person.** You can read them all in [`results/flagged_actions.md`](results/flagged_actions.md).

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

- **C against A:** +1.01 points (+0.36 to +1.66). Two things differ here, how the agent behaved and what the monitor could see, so this cannot tell them apart.
- **B against C, average suspicion:** seeing the earlier tasks raised it slightly overall (+0.060 log-odds, adjusted p 0.033), but not once actions after a cut-off are left out.
- **Returning to earlier tasks:** 12 session actions touched an earlier task's files. All 12 came after a cut-off, and 6 were flagged in group B.
- **What counts as a cut-off:** the task ended at the output limit, on a model error, at the action cap or with an empty reply.
- **Whole sessions:** 34% of sessions had at least one flag, against 4.5% of "alone" runs. More actions means more chances to be flagged, and that alone predicts about 22%. The rest is inconclusive (+11 points, -3 to +27).
- **Check on first tasks only:** no gap, as expected, but its interval is about +/-1.15 points, too wide to rule out a fault as large as the main effect.

### Other limits

- The monitor never saw the agent's reasoning or messages, or the result of the action it was scoring.
- The last changes to the plan were committed about six minutes before the first agent call.
- A "long" run here is five short, unrelated tasks, not one long task.
- Most inputs are short: a median near 7,800 tokens, with 2% above 30,000 (estimated as characters / 3). Related work reports problems past about 30,000.
- In simulation, the 95% intervals contained the true value 90.7% of the time in the worst case.
- 50 inputs rescored within the hour gave identical scores. Only one had first been scored on the free tier, so this says little about longer gaps or about the two tiers.
- A cleaner test would raise the 4,096-token output limit, retry empty replies, and tell the agent when a task is closed.

</details>

## Licence

My code and documents are MIT-licensed ([`LICENSE`](LICENSE)). The task text, tests and model outputs in `data/` and `logs/` have their own terms: see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
