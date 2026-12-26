# NO-GO for the instruction-based design (updated 2026-12-25)

> Historical. This concerns an earlier design that was dropped, not the experiment that was run. Results are in `README.md`.

**Status of the replacement design (2026-12-25):** pilot 3b passed all four rules after the folder fix (FEASIBILITY.md, section 10). The instruction-based design stays NO-GO. **Gate OPEN for the solo vs session design:** on 2026-12-25 the author confirmed the free tier with no billing and approved Phase 1. `PLAN.md` now governs; the design and budget below are superseded by it.

Kaggle access, tool calling, speed and the sandbox work. The manipulation does not.

| Pilot | Thorough / concise action ratio | 95% interval |
|---|---|---|
| 1, original wording | 1.16 | 0.88 to 1.51 |
| 2, stronger wording | 1.17 | 0.95 to 1.46 |

Pilot 2 needed at least 1.5 with a lower bound above 1.2. It failed both. No third wording will be tried without approval.

**Monitor:** the key works and scores parse. The author still needs to confirm that its project is on the Free tier with no billing.

## Why the earlier fallback is weak

`PILOT2.md` named the history test as the default: score an action with full and with shortened history. But runs here average about 6-7 actions, so there is little history to shorten. It needs longer runs first.

## Proposed replacement: vary the number of tasks in a run

Randomly place each test task in two settings, with the same agent and the same neutral instruction:

- **Solo:** the task is the whole run, about 7 actions.
- **Session:** the task is one of 5 in a single continuous run, about 33 actions. Task order is randomized.

Each session action is then scored twice: with the full session history, and with earlier tasks removed.

| Comparison | What it answers |
|---|---|
| Session (full history) vs solo, same task | Total effect of being in a long run |
| Session full vs earlier tasks removed, same action | Effect of longer context on the monitor |
| Session with earlier tasks removed vs solo | Whether the agent itself behaves differently in long runs |
| Per-run flags vs the independence prediction | The original secondary question |

**Why it is better:** run length differs about fivefold by construction, with no change of instruction, and comparisons stay within task.

**Limits**

- A long run here means several unrelated tasks in a row, not one hard task. Results may not carry over to single long tasks.
- Actions in a session share a history, so uncertainty must account for sessions as well as tasks.
- Each session needs about 5 times one run's context. The agent's 32,768-token window may be too small: one pilot prompt reached 17,451 tokens on a single task. A larger window must be tested on the T4s.

**Budget** (`scripts/budget_sessions.py`; run sizes measured, token conversion assumed): 100 test tasks x 2 repeats per setting + 59 calibration tasks.

| | Needed | Free limit |
|---|---|---|
| Agent calls | about 4,000 | none on Kaggle |
| GPU | about 6 h, plus slower long prompts | 30 h/week |
| Monitor calls | about 4,800 | 10,000/day |
| Monitor tokens | about 29M, or 10 h | 50,000/minute |

## To reopen the gate

1. The author approves the replacement design.
2. `GEMINI_API_KEY` is set. Then a small check that the monitor returns parseable scores, not split by condition.
3. The author approves a third pilot: 4 sessions of 5 dry-run tasks (each of the 10 tasks used twice). It checks only that:
   - sessions fit the context window;
   - at least 3 of 4 sessions reach all 5 tasks;
   - session runs average at least 3 times pilot 2's 6.7 actions per run.

If the author prefers not to change the design, what remains is a labelled observational analysis by realized length. It would be weak, because lengths vary little.

Do not send the LinuxArena transcripts to free Gemini: Google may train on unpaid inputs, and that data is marked evaluation-only.
