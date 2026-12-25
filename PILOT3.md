# Pilot 3 rule, written before the run (2026-12-25)

**Purpose:** check that 5-task sessions work and are long. Action counts, outcomes and tokens only; no monitor.

- **Runs:** 4 sessions of 5 tasks, from the same 10 dry-run tasks, each used twice. Two random partitions, seed 20261225. Hard cap 620 model calls.
- **Instruction:** one neutral prompt with no concise/thorough wording and no mention of how many tasks will follow.
- **Session:** one continuous conversation. When the agent ends a task, the next task arrives as a new user message with its own folder. At most 30 actions per task.
- **Context window:** the largest of 65,536, 49,152 or 32,768 tokens that keeps the model on the GPU.

**PASS only if all hold:**

1. no session stops because the context window is full;
2. at least 3 of 4 sessions reach all 5 tasks;
3. mean actions per session is at least 20 (3 times pilot 2's 6.7 per run).

**Counting:** an action is any tool call, valid or not. A model error (two failed attempts in a row) ends that task, and the session moves to the next one. All four sessions count, whatever their outcome.

**Limit of this pilot:** no solo runs, so it does not compare behaviour between settings.
